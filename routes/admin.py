#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-09 - voca-web - 관리자 전용 운영 콘솔 (4탭 세분화 + SVG 꺾은선 그래프)
# 파일 위치: routes/admin.py

from datetime import date, timedelta

from flask import Blueprint, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from config import today_kst
from db import request_db
from routes.auth import admin_required, current_user_id

bp = Blueprint("admin", __name__)


def _build_line_chart(points_data: list[dict], value_key: str, max_val: int) -> dict:
    """순수 SVG 꺾은선 그래프 좌표(viewBox 0 0 600 160)를 계산한다."""
    w, h, pad_x, pad_y = 600, 160, 24, 18
    n = len(points_data)
    if n == 0:
        return {"points": "", "area": "", "nodes": []}
    step_x = (w - pad_x * 2) / max(1, n - 1)
    top = max(1, max_val)
    nodes = []
    coords = []
    for idx, item in enumerate(points_data):
        val = item[value_key]
        x = round(pad_x + idx * step_x, 1)
        y = round(h - pad_y - (val / top) * (h - pad_y * 2), 1)
        coords.append(f"{x},{y}")
        nodes.append({"x": x, "y": y, "val": val, "label": item["label"]})
    pts = " ".join(coords)
    first_x = nodes[0]["x"]
    last_x = nodes[-1]["x"]
    base_y = h - pad_y
    area = f"{first_x},{base_y} {pts} {last_x},{base_y}"
    return {"points": pts, "area": area, "nodes": nodes}


@bp.get("")
@admin_required
def index():
    conn = request_db()
    tab = request.args.get("tab", "overview")
    if tab not in ("overview", "users", "words", "exams"):
        tab = "overview"
    q = (request.args.get("q") or "").strip()

    stats = {
        "user_count": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "public_user_count": conn.execute(
            "SELECT COUNT(*) FROM users WHERE is_public = 1"
        ).fetchone()[0],
        "word_count": conn.execute("SELECT COUNT(*) FROM words").fetchone()[0],
        "study_count": conn.execute("SELECT COUNT(*) FROM study_log").fetchone()[0],
        "exam_count": conn.execute(
            "SELECT COUNT(*) FROM exam_attempt WHERE submitted_at IS NOT NULL"
        ).fetchone()[0],
        "star_count": conn.execute("SELECT COUNT(*) FROM user_word_stars").fetchone()[0],
        "schema_version": conn.execute("PRAGMA user_version").fetchone()[0],
    }

    # 최근 7일 전체 서비스 활동량 (꺾은선 그래프용)
    ref_date = date.fromisoformat(today_kst())
    daily_map: dict[str, int] = {}
    for row in conn.execute(
        "SELECT substr(studied_at, 1, 10) AS d, COUNT(*) AS c FROM study_log GROUP BY d"
    ).fetchall():
        if row["d"]:
            daily_map[row["d"]] = daily_map.get(row["d"], 0) + (row["c"] or 0)
    for row in conn.execute(
        "SELECT substr(submitted_at, 1, 10) AS d, COUNT(*) AS c "
        "FROM exam_attempt WHERE submitted_at IS NOT NULL GROUP BY d"
    ).fetchall():
        if row["d"]:
            daily_map[row["d"]] = daily_map.get(row["d"], 0) + (row["c"] or 0)

    raw_7d = []
    max_act = 1
    for offset in range(6, -1, -1):
        d_str = (ref_date - timedelta(days=offset)).isoformat()
        c = daily_map.get(d_str, 0)
        max_act = max(max_act, c)
        raw_7d.append({"label": d_str[5:], "count": c})
    line_chart = _build_line_chart(raw_7d, "count", max_act)

    where = ""
    params: tuple = ()
    if q:
        where = "WHERE u.username LIKE ?"
        params = (f"%{q}%",)

    users = conn.execute(
        f"SELECT u.id, u.username, u.is_public, u.is_admin, u.created_at, "
        f"(SELECT COUNT(*) FROM study_log sl WHERE sl.user_id = u.id) AS study_cnt, "
        f"(SELECT COUNT(*) FROM exam_attempt ea WHERE ea.user_id = u.id AND ea.submitted_at IS NOT NULL) AS exam_cnt "
        f"FROM users u {where} ORDER BY u.id DESC LIMIT 50",
        params,
    ).fetchall()

    recent_words = conn.execute(
        "SELECT id, en, ko, created_at FROM words ORDER BY id DESC LIMIT 20"
    ).fetchall()

    recent_exams = conn.execute(
        "SELECT ea.id, COALESCE(u.username, '게스트') AS username, ea.direction, "
        "ea.total, ea.correct, ea.submitted_at "
        "FROM exam_attempt ea "
        "LEFT JOIN users u ON u.id = ea.user_id "
        "WHERE ea.submitted_at IS NOT NULL "
        "ORDER BY ea.id DESC LIMIT 25"
    ).fetchall()

    return render_template(
        "admin/index.html",
        tab=tab,
        stats=stats,
        line_chart=line_chart,
        users=users,
        recent_words=recent_words,
        recent_exams=recent_exams,
        q=q,
        msg=request.args.get("msg", ""),
        err=request.args.get("err", ""),
    )


@bp.post("/users/<int:target_id>/toggle-admin")
@admin_required
def toggle_admin(target_id: int):
    conn = request_db()
    if target_id == current_user_id():
        return redirect(url_for("admin.index", tab="users", err="본인 계정의 관리자 권한은 해제할 수 없습니다."))
    row = conn.execute("SELECT id, username, is_admin FROM users WHERE id = ?", (target_id,)).fetchone()
    if row is None:
        return redirect(url_for("admin.index", tab="users", err="존재하지 않는 사용자입니다."))
    new_val = 0 if row["is_admin"] else 1
    conn.execute("UPDATE users SET is_admin = ? WHERE id = ?", (new_val, target_id))
    conn.commit()
    state = "관리자 부여" if new_val else "일반 회원 전환"
    return redirect(url_for("admin.index", tab="users", msg=f"{row['username']} 계정을 {state} 처리했습니다."))


@bp.post("/users/<int:target_id>/toggle-public")
@admin_required
def toggle_public(target_id: int):
    conn = request_db()
    row = conn.execute("SELECT id, username, is_public FROM users WHERE id = ?", (target_id,)).fetchone()
    if row is None:
        return redirect(url_for("admin.index", tab="users", err="존재하지 않는 사용자입니다."))
    new_val = 0 if row["is_public"] else 1
    conn.execute("UPDATE users SET is_public = ? WHERE id = ?", (new_val, target_id))
    conn.commit()
    state = "통계 공개" if new_val else "통계 비공개"
    return redirect(url_for("admin.index", tab="users", msg=f"{row['username']} 계정을 {state}로 변경했습니다."))


@bp.post("/users/<int:target_id>/reset-pw")
@admin_required
def reset_user_password(target_id: int):
    conn = request_db()
    row = conn.execute("SELECT id, username FROM users WHERE id = ?", (target_id,)).fetchone()
    if row is None:
        return redirect(url_for("admin.index", tab="users", err="존재하지 않는 사용자입니다."))
    pw_hash = generate_password_hash("temp1234", method="pbkdf2:sha256")
    conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (pw_hash, target_id))
    conn.commit()
    return redirect(url_for("admin.index", tab="users", msg=f"{row['username']} 비밀번호를 임시 비밀번호(temp1234)로 초기화했습니다."))

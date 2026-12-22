#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-22 - voca-web - 관리자 전용 운영 콘솔 (대시보드 · 회원 관리 · 단어 DB · 학습/시험 분석)
# 파일 위치: routes/admin.py

from datetime import date, timedelta

from flask import Blueprint, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from config import today_kst
from db import request_db
from routes.auth import admin_required, current_user_id
from services import auth_service as auth
from services import word_service as ws
from services.auth_service import AuthError
from services.word_service import WordError

bp = Blueprint("admin", __name__)

ADMIN_WORDS_PER_PAGE = 20

QTYPE_LABELS = (
    ("short", "주관식"),
    ("choice", "객관식"),
    ("ox", "OX 퀴즈"),
    ("listening", "듣기"),
)

DIRECTION_LABELS = (
    ("en_ko", "영 → 한"),
    ("ko_en", "한 → 영"),
    ("mixed", "섞기"),
)


def _like_pattern(q: str) -> str:
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _build_line_chart(points_data: list[dict], value_key: str, max_val: int) -> dict:
    """순수 SVG 꺾은선 그래프 좌표(viewBox 0 0 600 160), 가로 보조선, % 오버레이 점 좌표를 계산한다."""
    w, h, pad_x, pad_y = 600, 160, 24, 18
    n = len(points_data)
    if n == 0:
        return {"points": "", "area": "", "nodes": [], "grid_lines": []}
    step_x = (w - pad_x * 2) / max(1, n - 1)
    top = max(1, max_val)
    plot_h = h - pad_y * 2
    nodes = []
    coords = []
    for idx, item in enumerate(points_data):
        val = item[value_key]
        x = round(pad_x + idx * step_x, 1)
        y = round(h - pad_y - (val / top) * plot_h, 1)
        coords.append(f"{x},{y}")
        nodes.append(
            {
                "x": x,
                "y": y,
                "x_pct": round(x / w * 100, 2),
                "y_pct": round(y / h * 100, 2),
                "val": val,
                "label": item["label"],
            }
        )
    pts = " ".join(coords)
    first_x = nodes[0]["x"]
    last_x = nodes[-1]["x"]
    base_y = h - pad_y
    area = f"{first_x},{base_y} {pts} {last_x},{base_y}"

    mid_y = round(pad_y + plot_h / 2, 1)
    grid_lines = [
        {"y": pad_y, "y_pct": round(pad_y / h * 100, 2), "val": top},
        {"y": mid_y, "y_pct": round(mid_y / h * 100, 2), "val": round(top / 2)},
        {"y": base_y, "y_pct": round(base_y / h * 100, 2), "val": 0},
    ]
    return {"points": pts, "area": area, "nodes": nodes, "grid_lines": grid_lines}


def _get_global_top_wrong(conn, limit: int = 5) -> list[dict]:
    """전체 회원 기준 오답이 많은 단어 상위 N개를 반환한다. 삭제된 단어는 제외한다."""
    rows = conn.execute(
        "SELECT w.id, w.en, w.ko, "
        "SUM(CASE WHEN ei.is_correct = 0 THEN 1 ELSE 0 END) AS wrong_count, "
        "COUNT(*) AS total_count "
        "FROM exam_item ei "
        "JOIN exam_attempt ea ON ea.id = ei.attempt_id "
        "JOIN words w ON w.id = ei.word_id "
        "WHERE ea.submitted_at IS NOT NULL "
        "  AND ei.word_id IS NOT NULL "
        "  AND ei.is_correct IS NOT NULL "
        "GROUP BY w.id, w.en, w.ko "
        "HAVING wrong_count > 0 "
        "ORDER BY wrong_count DESC, total_count DESC, w.id ASC "
        "LIMIT ?",
        (limit,),
    ).fetchall()
    result = []
    for r in rows:
        total = r["total_count"] or 0
        wrong = r["wrong_count"] or 0
        result.append(
            {
                "id": r["id"],
                "en": r["en"],
                "ko": r["ko"],
                "wrong_count": wrong,
                "total_count": total,
                "wrong_rate": round(wrong * 100 / total) if total else 0,
            }
        )
    return result


def _get_accuracy_class(pct: int | None) -> str:
    """정답률 구간별 칩 클래스를 반환한다 (80%↑ 초록 / 50~79% 기본 / 50%↓ 빨강)."""
    if pct is None:
        return ""
    if pct >= 80:
        return "chip-success"
    if pct < 50:
        return "chip-error"
    return ""


def _redirect_users(msg: str = "", err: str = ""):
    params: dict[str, str] = {"tab": "users"}
    q = (request.form.get("q") or "").strip()
    user_filter = (request.form.get("filter") or "all").strip()
    user_sort = (request.form.get("sort") or "recent").strip()
    if q:
        params["q"] = q
    if user_filter in ("public", "private", "admin"):
        params["filter"] = user_filter
    if user_sort in ("active", "exams"):
        params["sort"] = user_sort
    if msg:
        params["msg"] = msg
    if err:
        params["err"] = err
    return redirect(url_for("admin.index", **params))


def _redirect_words(msg: str = "", err: str = ""):
    params: dict[str, str | int] = {"tab": "words"}
    q = (request.form.get("q") or "").strip()
    raw_page = (request.form.get("page") or "").strip()
    if q:
        params["q"] = q
    if raw_page.isdigit() and int(raw_page) > 1:
        params["page"] = int(raw_page)
    if msg:
        params["msg"] = msg
    if err:
        params["err"] = err
    return redirect(url_for("admin.index", **params))


@bp.get("")
@admin_required
def index():
    conn = request_db()
    tab = (request.args.get("tab") or "overview").strip()
    if tab == "exams":
        tab = "analytics"
    if tab not in ("overview", "users", "words", "analytics"):
        tab = "overview"

    q = (request.args.get("q") or "").strip()
    user_filter = (request.args.get("filter") or "all").strip()
    if user_filter not in ("all", "public", "private", "admin"):
        user_filter = "all"
    user_sort = (request.args.get("sort") or "recent").strip()
    if user_sort not in ("recent", "active", "exams"):
        user_sort = "recent"

    today_str = today_kst()
    ref_date = date.fromisoformat(today_str)
    since_7d_str = (ref_date - timedelta(days=6)).isoformat()

    user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    public_user_count = conn.execute(
        "SELECT COUNT(*) FROM users WHERE is_public = 1"
    ).fetchone()[0]
    admin_count = conn.execute(
        "SELECT COUNT(*) FROM users WHERE is_admin = 1"
    ).fetchone()[0]
    private_user_count = max(0, user_count - public_user_count)

    word_count = conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]
    study_count = conn.execute("SELECT COUNT(*) FROM study_log").fetchone()[0]
    exam_agg = conn.execute(
        "SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS sum_total, "
        "COALESCE(SUM(correct), 0) AS sum_correct "
        "FROM exam_attempt WHERE submitted_at IS NOT NULL"
    ).fetchone()
    exam_count = exam_agg["cnt"] or 0
    total_exam_items = exam_agg["sum_total"] or 0
    correct_exam_items = exam_agg["sum_correct"] or 0
    avg_accuracy = (
        round(correct_exam_items * 100 / total_exam_items) if total_exam_items else None
    )

    today_study = conn.execute(
        "SELECT COUNT(*) FROM study_log WHERE substr(studied_at, 1, 10) = ?",
        (today_str,),
    ).fetchone()[0]
    today_exam = conn.execute(
        "SELECT COUNT(*) FROM exam_attempt "
        "WHERE submitted_at IS NOT NULL AND substr(submitted_at, 1, 10) = ?",
        (today_str,),
    ).fetchone()[0]
    today_activity = today_study + today_exam

    active_users_7d = conn.execute(
        "SELECT COUNT(DISTINCT uid) FROM ("
        "  SELECT user_id AS uid FROM study_log "
        "  WHERE user_id > 0 AND substr(studied_at, 1, 10) >= ? "
        "  UNION "
        "  SELECT user_id AS uid FROM exam_attempt "
        "  WHERE user_id > 0 AND submitted_at IS NOT NULL AND substr(submitted_at, 1, 10) >= ?"
        ")",
        (since_7d_str, since_7d_str),
    ).fetchone()[0]

    stats = {
        "user_count": user_count,
        "public_user_count": public_user_count,
        "private_user_count": private_user_count,
        "admin_count": admin_count,
        "word_count": word_count,
        "study_count": study_count,
        "exam_count": exam_count,
        "total_exam_items": total_exam_items,
        "correct_exam_items": correct_exam_items,
        "avg_accuracy": avg_accuracy,
        "today_study": today_study,
        "today_exam": today_exam,
        "today_activity": today_activity,
        "active_users_7d": active_users_7d,
        "star_count": conn.execute("SELECT COUNT(*) FROM user_word_stars").fetchone()[0],
        "schema_version": conn.execute("PRAGMA user_version").fetchone()[0],
    }

    # 최근 7일 전체 서비스 활동량 (꺾은선 그래프용)
    daily_study_map: dict[str, int] = {}
    daily_exam_map: dict[str, int] = {}
    for row in conn.execute(
        "SELECT substr(studied_at, 1, 10) AS d, COUNT(*) AS c "
        "FROM study_log WHERE substr(studied_at, 1, 10) >= ? GROUP BY d",
        (since_7d_str,),
    ).fetchall():
        if row["d"]:
            daily_study_map[row["d"]] = row["c"] or 0
    for row in conn.execute(
        "SELECT substr(submitted_at, 1, 10) AS d, COUNT(*) AS c "
        "FROM exam_attempt WHERE submitted_at IS NOT NULL AND substr(submitted_at, 1, 10) >= ? "
        "GROUP BY d",
        (since_7d_str,),
    ).fetchall():
        if row["d"]:
            daily_exam_map[row["d"]] = row["c"] or 0

    raw_7d = []
    max_act = 1
    study_7d = 0
    exam_7d = 0
    for offset in range(6, -1, -1):
        d_str = (ref_date - timedelta(days=offset)).isoformat()
        s_cnt = daily_study_map.get(d_str, 0)
        e_cnt = daily_exam_map.get(d_str, 0)
        study_7d += s_cnt
        exam_7d += e_cnt
        c = s_cnt + e_cnt
        max_act = max(max_act, c)
        raw_7d.append({"label": d_str[5:], "count": c})
    line_chart = _build_line_chart(raw_7d, "count", max_act)

    # 대시보드 하단 2열 요약 데이터
    top_wrong_5 = _get_global_top_wrong(conn, limit=5) if tab == "overview" else []
    recent_users = (
        conn.execute(
            "SELECT id, username, is_public, is_admin, created_at "
            "FROM users ORDER BY id DESC LIMIT 5"
        ).fetchall()
        if tab == "overview"
        else []
    )
    week_summary = {
        "study_7d": study_7d,
        "exam_7d": exam_7d,
        "total_7d": study_7d + exam_7d,
        "active_users_7d": active_users_7d,
    }

    # 회원 관리 탭 데이터
    users = []
    if tab == "users":
        u_clauses: list[str] = []
        u_params: list = []
        if user_filter == "public":
            u_clauses.append("u.is_public = 1")
        elif user_filter == "private":
            u_clauses.append("u.is_public = 0")
        elif user_filter == "admin":
            u_clauses.append("u.is_admin = 1")
        if q:
            u_clauses.append("u.username LIKE ? ESCAPE '\\'")
            u_params.append(_like_pattern(q))
        u_where = f"WHERE {' AND '.join(u_clauses)}" if u_clauses else ""
        if user_sort == "active":
            u_order = "(study_cnt + exam_cnt) DESC, u.id DESC"
        elif user_sort == "exams":
            u_order = "exam_cnt DESC, study_cnt DESC, u.id DESC"
        else:
            u_order = "u.id DESC"
        users = conn.execute(
            f"SELECT u.id, u.username, u.is_public, u.is_admin, u.created_at, "
            f"(SELECT COUNT(*) FROM study_log sl WHERE sl.user_id = u.id) AS study_cnt, "
            f"(SELECT COUNT(*) FROM exam_attempt ea WHERE ea.user_id = u.id AND ea.submitted_at IS NOT NULL) AS exam_cnt "
            f"FROM users u {u_where} ORDER BY {u_order} LIMIT 100",
            tuple(u_params),
        ).fetchall()

    # 단어 DB 탭 데이터 (검색 + 페이징)
    word_rows = []
    word_total = word_count
    word_page = max(1, request.args.get("page", default=1, type=int))
    word_pages = 1
    if tab == "words":
        w_clauses: list[str] = []
        w_params: list = []
        if q:
            pattern = _like_pattern(q)
            w_clauses.append("(en LIKE ? ESCAPE '\\' OR ko LIKE ? ESCAPE '\\')")
            w_params.extend([pattern, pattern])
        w_where = f"WHERE {' AND '.join(w_clauses)}" if w_clauses else ""
        word_total = conn.execute(
            f"SELECT COUNT(*) FROM words {w_where}", tuple(w_params)
        ).fetchone()[0]
        word_pages = max(1, -(-word_total // ADMIN_WORDS_PER_PAGE))
        if word_page > word_pages:
            word_page = word_pages
        offset = (word_page - 1) * ADMIN_WORDS_PER_PAGE
        word_rows = conn.execute(
            f"SELECT id, en, ko, created_at FROM words {w_where} "
            f"ORDER BY id DESC LIMIT ? OFFSET ?",
            (*w_params, ADMIN_WORDS_PER_PAGE, offset),
        ).fetchall()

    # 학습·시험 분석 탭 데이터
    qtype_stats: list[dict] = []
    direction_stats: list[dict] = []
    score_bands: dict = {
        "high": 0,
        "mid": 0,
        "low": 0,
        "high_pct": 0,
        "mid_pct": 0,
        "low_pct": 0,
        "total": 0,
    }
    top_wrong_10: list[dict] = []
    member_perf: list[dict] = []
    filtered_perf_summary = {
        "member_count": 0,
        "exam_count": 0,
        "total_items": 0,
        "avg_accuracy": None,
    }

    if tab == "analytics":
        qtype_map = {
            r["qtype"]: (r["total_cnt"] or 0, r["correct_cnt"] or 0)
            for r in conn.execute(
                "SELECT ei.qtype, COUNT(*) AS total_cnt, "
                "SUM(CASE WHEN ei.is_correct = 1 THEN 1 ELSE 0 END) AS correct_cnt "
                "FROM exam_item ei "
                "JOIN exam_attempt ea ON ea.id = ei.attempt_id "
                "WHERE ea.submitted_at IS NOT NULL AND ei.is_correct IS NOT NULL "
                "GROUP BY ei.qtype"
            ).fetchall()
        }
        for key, label in QTYPE_LABELS:
            t_cnt, c_cnt = qtype_map.get(key, (0, 0))
            pct = round(c_cnt * 100 / t_cnt) if t_cnt else None
            qtype_stats.append(
                {
                    "key": key,
                    "label": label,
                    "total": t_cnt,
                    "correct": c_cnt,
                    "accuracy": pct,
                    "badge_class": _get_accuracy_class(pct),
                }
            )

        dir_map = {
            r["direction"]: (
                r["attempts"] or 0,
                r["sum_total"] or 0,
                r["sum_correct"] or 0,
            )
            for r in conn.execute(
                "SELECT direction, COUNT(*) AS attempts, "
                "COALESCE(SUM(total), 0) AS sum_total, "
                "COALESCE(SUM(correct), 0) AS sum_correct "
                "FROM exam_attempt WHERE submitted_at IS NOT NULL "
                "GROUP BY direction"
            ).fetchall()
        }
        for key, label in DIRECTION_LABELS:
            att, t_cnt, c_cnt = dir_map.get(key, (0, 0, 0))
            pct = round(c_cnt * 100 / t_cnt) if t_cnt else None
            direction_stats.append(
                {
                    "key": key,
                    "label": label,
                    "attempts": att,
                    "total": t_cnt,
                    "correct": c_cnt,
                    "accuracy": pct,
                    "badge_class": _get_accuracy_class(pct),
                }
            )

        band_rows = conn.execute(
            "SELECT total, correct FROM exam_attempt WHERE submitted_at IS NOT NULL"
        ).fetchall()
        b_high = b_mid = b_low = 0
        for r in band_rows:
            t = r["total"] or 0
            c = r["correct"] or 0
            pct = round(c * 100 / t) if t else 0
            if pct >= 80:
                b_high += 1
            elif pct >= 50:
                b_mid += 1
            else:
                b_low += 1
        b_total = len(band_rows)
        score_bands = {
            "high": b_high,
            "mid": b_mid,
            "low": b_low,
            "high_pct": round(b_high * 100 / b_total) if b_total else 0,
            "mid_pct": round(b_mid * 100 / b_total) if b_total else 0,
            "low_pct": round(b_low * 100 / b_total) if b_total else 0,
            "total": b_total,
        }

        top_wrong_10 = _get_global_top_wrong(conn, limit=10)

        # 회원별 누적 학습·시험 성과 요약 (아이디 검색 지원, 게스트 응시 포함)
        perf_rows = conn.execute(
            "SELECT u.id AS user_id, u.username, u.is_public, "
            "(SELECT COUNT(*) FROM study_log sl WHERE sl.user_id = u.id) AS study_cnt, "
            "COUNT(ea.id) AS exam_cnt, "
            "COALESCE(SUM(ea.total), 0) AS total_items, "
            "COALESCE(SUM(ea.correct), 0) AS correct_items, "
            "MAX(ea.submitted_at) AS last_exam_at "
            "FROM users u "
            "LEFT JOIN exam_attempt ea ON ea.user_id = u.id AND ea.submitted_at IS NOT NULL "
            "GROUP BY u.id, u.username, u.is_public "
            "ORDER BY exam_cnt DESC, study_cnt DESC, u.id DESC"
        ).fetchall()

        guest_row = conn.execute(
            "SELECT 0 AS user_id, '게스트' AS username, 0 AS is_public, "
            "(SELECT COUNT(*) FROM study_log sl WHERE sl.user_id = 0) AS study_cnt, "
            "COUNT(ea.id) AS exam_cnt, "
            "COALESCE(SUM(ea.total), 0) AS total_items, "
            "COALESCE(SUM(ea.correct), 0) AS correct_items, "
            "MAX(ea.submitted_at) AS last_exam_at "
            "FROM exam_attempt ea "
            "WHERE ea.user_id = 0 AND ea.submitted_at IS NOT NULL"
        ).fetchone()

        combined = list(perf_rows)
        if guest_row and ((guest_row["exam_cnt"] or 0) > 0 or (guest_row["study_cnt"] or 0) > 0):
            combined.append(guest_row)

        q_lower = q.lower()
        sum_exams = 0
        sum_items = 0
        sum_correct = 0
        for r in combined:
            uname = r["username"] or "게스트"
            if q_lower and q_lower not in uname.lower():
                continue
            t_items = r["total_items"] or 0
            c_items = r["correct_items"] or 0
            e_cnt = r["exam_cnt"] or 0
            pct = round(c_items * 100 / t_items) if t_items else None
            sum_exams += e_cnt
            sum_items += t_items
            sum_correct += c_items
            member_perf.append(
                {
                    "user_id": r["user_id"],
                    "username": uname,
                    "is_public": bool(r["is_public"]),
                    "study_cnt": r["study_cnt"] or 0,
                    "exam_cnt": e_cnt,
                    "total_items": t_items,
                    "correct_items": c_items,
                    "accuracy": pct,
                    "badge_class": _get_accuracy_class(pct),
                    "last_exam_at": r["last_exam_at"] or "",
                }
            )
        filtered_perf_summary = {
            "member_count": len(member_perf),
            "exam_count": sum_exams,
            "total_items": sum_items,
            "avg_accuracy": round(sum_correct * 100 / sum_items) if sum_items else None,
        }

    return render_template(
        "admin/index.html",
        tab=tab,
        stats=stats,
        line_chart=line_chart,
        top_wrong_5=top_wrong_5,
        recent_users=recent_users,
        week_summary=week_summary,
        users=users,
        user_filter=user_filter,
        user_sort=user_sort,
        word_rows=word_rows,
        word_total=word_total,
        word_page=word_page,
        word_pages=word_pages,
        word_per_page=ADMIN_WORDS_PER_PAGE,
        qtype_stats=qtype_stats,
        direction_stats=direction_stats,
        score_bands=score_bands,
        top_wrong_10=top_wrong_10,
        member_perf=member_perf,
        filtered_perf_summary=filtered_perf_summary,
        q=q,
        msg=request.args.get("msg", ""),
        err=request.args.get("err", ""),
    )


@bp.post("/users/<int:target_id>/toggle-admin")
@admin_required
def toggle_admin(target_id: int):
    conn = request_db()
    if target_id == current_user_id():
        return _redirect_users(err="본인 계정의 관리자 권한은 해제할 수 없습니다.")
    row = conn.execute(
        "SELECT id, username, is_admin FROM users WHERE id = ?", (target_id,)
    ).fetchone()
    if row is None:
        return _redirect_users(err="존재하지 않는 사용자입니다.")
    new_val = 0 if row["is_admin"] else 1
    conn.execute("UPDATE users SET is_admin = ? WHERE id = ?", (new_val, target_id))
    conn.commit()
    state = "관리자 부여" if new_val else "일반 회원 전환"
    return _redirect_users(msg=f"{row['username']} 계정을 {state} 처리했습니다.")


@bp.post("/users/<int:target_id>/toggle-public")
@admin_required
def toggle_public(target_id: int):
    conn = request_db()
    row = conn.execute(
        "SELECT id, username, is_public FROM users WHERE id = ?", (target_id,)
    ).fetchone()
    if row is None:
        return _redirect_users(err="존재하지 않는 사용자입니다.")
    new_val = 0 if row["is_public"] else 1
    conn.execute("UPDATE users SET is_public = ? WHERE id = ?", (new_val, target_id))
    conn.commit()
    state = "통계 공개" if new_val else "통계 비공개"
    return _redirect_users(msg=f"{row['username']} 계정을 {state}로 변경했습니다.")


@bp.post("/users/<int:target_id>/reset-pw")
@admin_required
def reset_user_password(target_id: int):
    conn = request_db()
    row = conn.execute(
        "SELECT id, username FROM users WHERE id = ?", (target_id,)
    ).fetchone()
    if row is None:
        return _redirect_users(err="존재하지 않는 사용자입니다.")
    pw_hash = generate_password_hash("temp1234", method="pbkdf2:sha256")
    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?", (pw_hash, target_id)
    )
    conn.commit()
    return _redirect_users(
        msg=f"{row['username']} 비밀번호를 임시 비밀번호(temp1234)로 초기화했습니다."
    )


@bp.post("/users/<int:target_id>/delete")
@admin_required
def delete_user(target_id: int):
    conn = request_db()
    if target_id == current_user_id():
        return _redirect_users(err="본인 계정은 관리자 콘솔에서 삭제할 수 없습니다.")
    try:
        deleted_name = auth.delete_user_by_admin(conn, target_id)
    except AuthError as e:
        return _redirect_users(err=str(e))
    return _redirect_users(
        msg=f"{deleted_name} 계정과 관련 학습·시험·별표·설정 데이터를 모두 삭제했습니다."
    )


@bp.post("/words")
@admin_required
def create_word():
    conn = request_db()
    try:
        ws.add_word(conn, request.form.get("en"), request.form.get("ko"))
    except WordError as e:
        return _redirect_words(err=str(e))
    return _redirect_words(msg="단어를 등록했습니다.")


@bp.post("/words/<int:word_id>/edit")
@admin_required
def edit_word(word_id: int):
    conn = request_db()
    try:
        ws.update_word(
            conn, word_id, request.form.get("en"), request.form.get("ko")
        )
    except WordError as e:
        return _redirect_words(err=str(e))
    return _redirect_words(msg="단어를 수정했습니다.")


@bp.post("/words/<int:word_id>/delete")
@admin_required
def delete_word(word_id: int):
    conn = request_db()
    try:
        ws.delete_word(conn, word_id)
    except WordError as e:
        return _redirect_words(err=str(e))
    return _redirect_words(msg="단어와 관련 이력을 삭제했습니다.")


@bp.get("/preview")
@admin_required
def preview():
    """관리자 전용 PC·모바일 2화면 실시간 동시 모니터링 페이지."""
    target = (request.args.get("target") or "overview").strip()
    if target not in ("overview", "users", "words", "analytics", "home"):
        target = "overview"
    device = (request.args.get("device") or "iphone").strip()
    if device not in ("iphone", "galaxy"):
        device = "iphone"
    target_urls = {
        "overview": url_for("admin.index", tab="overview"),
        "users": url_for("admin.index", tab="users"),
        "words": url_for("admin.index", tab="words"),
        "analytics": url_for("admin.index", tab="analytics"),
        "home": url_for("index"),
    }
    return render_template(
        "admin/preview.html",
        target=target,
        device=device,
        initial_url=target_urls[target],
        target_urls=target_urls,
    )

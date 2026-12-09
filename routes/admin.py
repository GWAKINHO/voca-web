#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-09 - voca-web - 관리자 모드 전환 및 관리자 대시보드 라우트
# 파일 위치: routes/admin.py

from flask import Blueprint, redirect, render_template, session, url_for

from db import request_db

bp = Blueprint("admin", __name__)


@bp.get("")
def index():
    conn = request_db()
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
    }
    recent_users = conn.execute(
        "SELECT id, username, is_public, created_at FROM users ORDER BY id DESC LIMIT 15"
    ).fetchall()
    recent_exams = conn.execute(
        "SELECT ea.id, COALESCE(u.username, '게스트') AS username, ea.direction, "
        "ea.total, ea.correct, ea.submitted_at "
        "FROM exam_attempt ea "
        "LEFT JOIN users u ON u.id = ea.user_id "
        "WHERE ea.submitted_at IS NOT NULL "
        "ORDER BY ea.id DESC LIMIT 15"
    ).fetchall()
    return render_template(
        "admin/index.html",
        stats=stats,
        recent_users=recent_users,
        recent_exams=recent_exams,
    )


@bp.post("/toggle")
def toggle():
    cur = bool(session.get("admin_mode"))
    session["admin_mode"] = not cur
    if session["admin_mode"]:
        return redirect(url_for("admin.index"))
    return redirect(url_for("index"))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - 학습 진척 통계 화면 라우트 (VOCA-FR-031~034, 043)
# 파일 위치: routes/stats.py

from flask import Blueprint, redirect, render_template, url_for

from db import request_db
from routes.admin import _build_line_chart
from routes.auth import current_user, current_user_id
from services import ranking_service as rk
from services import stats_service as st

# app.py 에서 url_prefix="/stats" 로 등록한다
bp = Blueprint("stats", __name__)


@bp.before_request
def _require_login():
    if current_user() is None:
        return redirect(url_for("auth.login_form", msg="로그인이 필요합니다."))


@bp.get("")
def index():
    conn = request_db()
    uid = current_user_id()
    attempts = st.get_exam_trend(conn, user_id=uid)
    chart_src = [{"label": f"{a['id']}회", "pct": a["percent"]} for a in reversed(attempts[:10])]
    line_chart = _build_line_chart(chart_src, "pct", 100)
    top_rankers = rk.list_public_ranking(conn)[:3]
    return render_template(
        "stats/index.html",
        progress=st.get_progress(conn, user_id=uid),
        attempts=attempts,
        line_chart=line_chart,
        daily=st.get_daily_exam_trend(conn, user_id=uid),
        top_wrong=st.get_top_wrong_words(conn, user_id=uid),
        top_rankers=top_rankers,
    )

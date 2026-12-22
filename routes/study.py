#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - 오늘 암기 카드(한 장씩)와 다음 카드 기록 라우트 (VOCA-FR-011~014)
# 파일 위치: routes/study.py

import sqlite3

from flask import Blueprint, redirect, render_template, request, session, url_for

from config import today_kst
from db import request_db
from routes.auth import current_user, current_user_id
from services import study_service as ss
from services import word_service as ws

# app.py 에서 url_prefix="/study" 로 등록한다
bp = Blueprint("study", __name__)


@bp.before_request
def _require_login():
    if current_user() is None:
        return redirect(url_for("auth.login_form", msg="로그인이 필요합니다."))


def _again_key(uid, day_no):
    return f"{uid}:{day_no}"


@bp.get("")
def today():
    conn = request_db()
    uid = current_user_id()
    day_no = ss.assign_today(conn, today_kst(), user_id=uid)
    base_cards = ss.build_cards(conn, day_no, user_id=uid) if day_no else []

    msg = request.args.get("msg", "")
    if not base_cards:
        return render_template("study/today.html", state="empty", msg=msg)

    again_map = session.get("study_again") or {}
    key = _again_key(uid, day_no)
    again_ids = again_map.get(key, [])
    by_id = {c["id"]: c for c in base_cards}
    retry_cards = [by_id[wid] for wid in again_ids if wid in by_id]
    cards = list(base_cards) + retry_cards

    i = max(0, request.args.get("i", default=0, type=int))
    if i >= len(cards):
        if key in again_map:
            again_map.pop(key, None)
            session["study_again"] = again_map
            session.modified = True
        return render_template(
            "study/today.html",
            state="done",
            day_no=day_no,
            total=len(cards),
            msg=msg,
        )

    starred_ids = ws.get_starred_ids(conn, user_id=uid)
    return render_template(
        "study/today.html",
        state="card",
        day_no=day_no,
        card=cards[i],
        cards=base_cards,
        starred_ids=starred_ids,
        i=i,
        total=len(cards),
        is_retry=i >= len(base_cards),
        retry_count=len(retry_cards),
        show=request.args.get("show") == "1",
        new_day=request.args.get("new") == "1",
    )


@bp.post("/again")
def review_again():
    """헷갈리는 카드를 오늘 학습 세션 끝에서 한 번 더 복습하도록 대기열에 추가한다."""
    conn = request_db()
    uid = current_user_id()
    word_id = request.form.get("word_id", type=int)
    i = request.form.get("i", default=0, type=int)
    day_no = ss.assign_today(conn, today_kst(), user_id=uid)
    if word_id and day_no:
        again_map = dict(session.get("study_again") or {})
        key = _again_key(uid, day_no)
        lst = list(again_map.get(key, []))
        if word_id not in lst:
            lst.append(word_id)
        again_map[key] = lst
        session["study_again"] = again_map
        session.modified = True
    return redirect(url_for("study.today", i=i + 1))


@bp.post("/next")
def next_card():
    """현재 카드를 본 것으로 기록하고 다음 카드로 간다 (FR-014).

    기록할 일차는 서버가 오늘 기준으로 다시 구한다. 폼 값은 믿지 않는다.
    """
    conn = request_db()
    uid = current_user_id()
    word_id = request.form.get("word_id", type=int)
    i = request.form.get("i", default=0, type=int)
    day_no = ss.assign_today(conn, today_kst(), user_id=uid)
    if word_id and day_no:
        try:
            ss.record_study(conn, word_id, day_no, user_id=uid)
        except sqlite3.IntegrityError:
            # 기록 사이에 단어가 삭제됐다면 기록 없이 넘어간다
            conn.rollback()
    return redirect(url_for("study.today", i=i + 1))


@bp.post("/next-day")
def next_day():
    """'다음 일차 시작': 오늘 날짜 안에서도 다음 일차를 새로 배정하고 그 일차의 첫 카드로 간다 (v4).

    배정할 단어가 없으면 안내 문구만 보여 준다.
    """
    conn = request_db()
    uid = current_user_id()
    day_no = ss.assign_next_day(conn, today_kst(), user_id=uid)
    if day_no is None:
        return redirect(url_for("study.today", msg="배정할 새 단어가 없습니다. 단어를 더 등록해 주세요."))
    return redirect(url_for("study.today", new=1))

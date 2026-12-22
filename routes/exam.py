#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - 시험 설정·출제·풀이·채점·결과 라우트 (VOCA-FR-021~026, 043)
# 파일 위치: routes/exam.py

from datetime import datetime

from flask import Blueprint, Response, abort, redirect, render_template, request, url_for

from db import request_db
from routes.auth import current_user, current_user_id
from services import exam_service as es
from services import qr_service
from services import settings_service as ssvc
from services import word_service as ws
from services.exam_service import ExamError, NotFoundError

# app.py 에서 url_prefix="/exam" 로 등록한다. 주소는 모두 url_for 로 만든다 (R-04)
bp = Blueprint("exam", __name__)


@bp.before_request
def _require_login():
    if current_user() is None:
        return redirect(url_for("auth.login_form", msg="로그인이 필요합니다."))


@bp.get("/new")
def new_form():
    conn = request_db()
    uid = current_user_id()
    word_count = conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]
    cfg = ssvc.get_settings(conn, user_id=uid)
    return render_template(
        "exam/new.html",
        word_count=word_count,
        settings=cfg,
        err=request.args.get("err", ""),
    )


@bp.post("")
def create():
    conn = request_db()
    uid = current_user_id()
    raw_count = request.form.get("count", "").strip()
    try:
        count = int(raw_count)
    except ValueError:
        return redirect(url_for("exam.new_form", err="문제 수는 숫자로 입력하세요."))

    direction = request.form.get("direction", "en_ko")
    qtypes = request.form.getlist("qtype")
    scope = request.form.get("scope", "all")

    try:
        attempt_id = es.create_attempt(
            conn, count, direction, qtypes, user_id=uid, scope=scope
        )
    except ExamError as e:
        return redirect(url_for("exam.new_form", err=str(e)))

    attempt = es.get_attempt(conn, attempt_id, user_id=uid)
    if attempt["total"] < count:
        return redirect(url_for("exam.take", attempt_id=attempt_id, requested=count))
    return redirect(url_for("exam.take", attempt_id=attempt_id))


@bp.get("/<int:attempt_id>")
def take(attempt_id):
    conn = request_db()
    uid = current_user_id()
    try:
        attempt = es.get_attempt(conn, attempt_id, user_id=uid)
    except NotFoundError:
        abort(404)

    if attempt["submitted_at"] is not None:
        return redirect(url_for("exam.result", attempt_id=attempt_id))

    items = es.get_items(conn, attempt_id, user_id=uid)
    requested = request.args.get("requested", type=int)
    notice = ""
    if requested and requested > attempt["total"]:
        notice = f"단어가 부족해 요청한 {requested}문제 대신 {attempt['total']}문제만 출제했습니다."

    return render_template(
        "exam/take.html",
        attempt=attempt,
        items=items,
        notice=notice,
    )


@bp.post("/<int:attempt_id>/submit")
def submit(attempt_id):
    conn = request_db()
    uid = current_user_id()
    try:
        items = es.get_items(conn, attempt_id, user_id=uid)
    except NotFoundError:
        abort(404)

    answers = {item["id"]: request.form.get(f"ans_{item['id']}", "") for item in items}
    es.grade(conn, attempt_id, answers, user_id=uid)
    return redirect(url_for("exam.result", attempt_id=attempt_id))


@bp.get("/<int:attempt_id>/result")
def result(attempt_id):
    conn = request_db()
    uid = current_user_id()
    try:
        attempt = es.get_attempt(conn, attempt_id, user_id=uid)
    except NotFoundError:
        abort(404)

    if attempt["submitted_at"] is None:
        return redirect(url_for("exam.take", attempt_id=attempt_id))

    items = es.get_items(conn, attempt_id, user_id=uid)
    wrong_items = [it for it in items if not it["is_correct"]]
    starred_ids = ws.get_starred_ids(conn, user_id=uid)
    total = attempt["total"]
    correct = attempt["correct"] or 0
    percent = round(correct * 100 / total) if total else 0

    # QR 은 로그인한 본인에게만 보인다 (VOCA-FR-063). 게스트(0)는 QR 을 만들지 않는다.
    show_qr = uid != 0
    return render_template(
        "exam/result.html",
        attempt=attempt,
        items=items,
        wrong_items=wrong_items,
        starred_ids=starred_ids,
        percent=percent,
        show_qr=show_qr,
        qr_src=url_for("exam.result_qr", attempt_id=attempt_id) if show_qr else "",
        qr_target=_result_summary(attempt) if show_qr else "",
    )


@bp.get("/<int:attempt_id>/qr")
def result_qr(attempt_id):
    """시험 점수 글자를 담은 QR 코드를 SVG 로 돌려준다 (VOCA-FR-063).

    로그인한 본인의 시험만 QR 을 만든다. 주소 없이 글자만 담으므로 어떤 호스트에서도 찍을 수 있다.
    """
    uid = current_user_id()
    if uid == 0:
        return redirect(url_for("auth.login_form", msg="로그인이 필요합니다."))
    conn = request_db()
    try:
        attempt = es.get_attempt(conn, attempt_id, user_id=uid)
    except NotFoundError:
        abort(404)
    return Response(qr_service.make_svg(_result_summary(attempt)), mimetype="image/svg+xml")


def _result_summary(attempt) -> str:
    """QR 에 담을 점수 글자. 이름·학번·계정 정보는 넣지 않는다."""
    stamp = attempt["submitted_at"] or ""
    try:
        when = datetime.fromisoformat(stamp).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        when = stamp[:16].replace("T", " ")
    total = attempt["total"] or 0
    correct = attempt["correct"] or 0
    percent = round(correct * 100 / total) if total else 0
    return f"SmartVoca 시험 결과\n{when}\n맞은 문항 {correct} / {total} ({percent}%)"

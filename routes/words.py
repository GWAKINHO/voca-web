#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - 단어 목록·등록·수정·삭제 라우트 (VOCA-FR-001, 002, 004)
# 파일 위치: routes/words.py

import csv
import io

from flask import Blueprint, Response, jsonify, redirect, render_template, request, url_for

from config import WORDS_PER_PAGE
from db import request_db
from routes.auth import current_user, current_user_id, login_required
from services import word_import as wi
from services import word_service as ws
from services.word_service import WordError

MAX_ERRORS_SHOWN = 20  # 가져오기 오류는 최대 이만큼만 화면에 보인다

SAMPLE_WORDS_CSV = "\n".join([
    "영단어,뜻",
    'abandon,"버리다, 포기하다"',
    "accurate,정확한",
    "adapt,적응하다",
    "ambitious,야망 있는",
    'benevolent,"자애로운, 친절한"',
    "clarify,명확히 하다",
    "concise,간결한",
    "consistent,일관된",
    'diligent,"부지런한, 성실한"',
    'eloquent,"유창한, 설득력 있는"',
    'empathy,"공감, 감정이입"',
    "enhance,향상시키다",
    "essential,필수적인",
    "flexible,유연한",
    "gratitude,감사",
    "innovative,혁신적인",
    "persistent,끈기 있는",
    "resilient,회복력 있는",
    "subtle,미묘한",
    "vibrant,활기찬",
])

# app.py 에서 url_prefix="/words" 로 등록한다. 주소는 모두 url_for 로 만든다 (R-04)
bp = Blueprint("words", __name__)


@bp.before_request
def _require_login():
    if current_user() is None:
        return redirect(url_for("auth.login_form", msg="로그인이 필요합니다."))


def _back(msg="", err=""):
    """목록 화면(또는 홈의 단어 목록/암기 섹션)으로 돌아간다."""
    nxt = request.form.get("next", "")
    if nxt == "home_words":
        return redirect(url_for("index", msg=msg, err=err) + "#sec-words")
    if nxt in ("home", "home_study"):
        return redirect(url_for("index", msg=msg, err=err) + "#sec-study")
    return redirect(url_for("words.list_words", msg=msg, err=err))


def _render_list(**extra):
    q = request.args.get("q", "").strip()
    filter_by = request.args.get("filter", "all").strip()
    if filter_by not in ("all", "starred", "wrong", "unstudied"):
        filter_by = "all"
    page = max(1, request.args.get("page", default=1, type=int))
    uid = current_user_id()
    rows, total = ws.list_words(
        request_db(), q=q, page=page, filter_by=filter_by, user_id=uid
    )
    pages = max(1, -(-total // WORDS_PER_PAGE))  # 올림 나눗셈
    starred_ids = ws.get_starred_ids(request_db(), user_id=uid)
    context = dict(
        rows=rows,
        q=q,
        filter_by=filter_by,
        page=page,
        pages=pages,
        total=total,
        per_page=WORDS_PER_PAGE,
        starred_ids=starred_ids,
        msg=request.args.get("msg", ""),
        err=request.args.get("err", ""),
    )
    context.update(extra)
    return render_template("words/list.html", **context)


@bp.get("")
def list_words():
    # 공용 단어 목록은 게스트도 본다. 추가·수정·삭제·가져오기·초기화는 로그인이 필요하다.
    return _render_list()


@bp.post("/import")
@login_required
def import_csv():
    """CSV 파일을 메모리에서 읽어 일괄 등록한다 (FR-003). 디스크에 저장하지 않는다 (A-7)."""
    upload = request.files.get("file")
    from_home = request.form.get("next") == "home_words"
    if upload is None or not upload.filename:
        if from_home:
            return _back(err="CSV 파일을 선택하세요.")
        return _render_list(err="CSV 파일을 선택하세요.")
    raw = upload.stream.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        if from_home:
            return _back(err="UTF-8 인코딩 CSV 파일만 가져올 수 있습니다.")
        return _render_list(err="UTF-8 인코딩 CSV 파일만 가져올 수 있습니다.")

    result = wi.import_csv_text(request_db(), text)
    result["error_total"] = len(result["errors"])
    result["errors"] = result["errors"][:MAX_ERRORS_SHOWN]
    if from_home:
        return _back(
            msg=(
                f"CSV 가져오기 완료 · 등록 {result['added']}개 · "
                f"중복 건너뜀 {result['duplicates']}개 · 오류 {result['error_total']}행"
            )
        )
    return _render_list(import_result=result)


@bp.post("")
@login_required
def create_word():
    try:
        ws.add_word(request_db(), request.form.get("en"), request.form.get("ko"))
    except WordError as e:
        return _back(err=str(e))
    return _back(msg="단어를 등록했습니다.")


@bp.post("/<int:word_id>/edit")
@login_required
def edit_word(word_id):
    try:
        ws.update_word(
            request_db(), word_id, request.form.get("en"), request.form.get("ko")
        )
    except WordError as e:
        return _back(err=str(e))
    return _back(msg="단어를 수정했습니다.")


@bp.post("/<int:word_id>/delete")
@login_required
def delete_word(word_id):
    try:
        ws.delete_word(request_db(), word_id)
    except WordError as e:
        return _back(err=str(e))
    return _back(msg="단어와 관련 이력을 삭제했습니다.")


@bp.get("/export.csv")
def export_csv():
    """등록된 단어장을 UTF-8 BOM CSV 파일로 내보낸다."""
    rows = request_db().execute("SELECT en, ko FROM words ORDER BY id").fetchall()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["영단어", "뜻"])
    for r in rows:
        writer.writerow([r["en"], r["ko"]])
    data = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return Response(
        data,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="smartvoca_words.csv"'},
    )


@bp.post("/<int:word_id>/star")
def toggle_star(word_id):
    """단어 즐겨찾기(별표) 토글. 게스트(user_id=0)도 사용 가능하다."""
    try:
        starred = ws.toggle_star(request_db(), word_id, user_id=current_user_id())
    except WordError as e:
        if request.headers.get("X-Requested-With") == "fetch":
            return jsonify({"error": str(e)}), 404
        return _back(err=str(e))
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify({"starred": starred})
    return _back(msg="별표를 변경했습니다.")


@bp.post("/seed-sample")
@login_required
def seed_sample_words():
    """신규 사용자 체험용 필수 영단어 20개를 중복 없이 일괄 등록한다."""
    result = wi.import_csv_text(request_db(), SAMPLE_WORDS_CSV)
    added = result["added"]
    msg = (
        f"필수 영단어 샘플 {added}개를 등록했습니다."
        if added > 0
        else "샘플 영단어 20개가 이미 모두 등록되어 있습니다."
    )
    if request.form.get("next") in ("home", "home_study", "home_words"):
        return _back(msg=msg)
    return _back(msg=msg)


@bp.post("/reset")
@login_required
def reset_all():
    """단어장과 모든 학습·시험 이력을 초기화한다 (데이터 설계서 §6.1)."""
    try:
        ws.reset_all_data(request_db(), request.form.get("confirm_text", ""))
    except WordError as e:
        return _back(err=str(e))
    return _back(msg="단어장과 모든 학습·시험 이력을 초기화했습니다.")

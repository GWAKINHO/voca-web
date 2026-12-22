#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - 회원 가입·로그인·로그아웃 라우트 및 세션 헬퍼 (VOCA-FR-041~043)
# 파일 위치: routes/auth.py

from functools import wraps

from flask import Blueprint, abort, g, jsonify, redirect, render_template, request, session, url_for

from db import request_db
from services import auth_service as auth
from services.auth_service import AuthError

# app.py 에서 url_prefix="/auth" 로 등록한다. 주소는 모두 url_for 로 만든다 (R-04)
bp = Blueprint("auth", __name__)


def current_user():
    """현재 로그인한 사용자 dict 를 돌려준다. 비로그인이면 None."""
    if "current_user" not in g:
        uid = session.get("user_id")
        if isinstance(uid, int) and uid > 0:
            user = auth.get_user(request_db(), uid)
            if user is None:
                session.pop("user_id", None)
            g.current_user = user
        else:
            g.current_user = None
    return g.current_user


def current_user_id() -> int:
    """현재 로그인한 사용자의 id 를 돌려준다. 비로그인이면 0 (게스트)."""
    user = current_user()
    return user["id"] if user else 0


def login_required(view):
    """로그인하지 않았으면 로그인 화면으로 보낸다 (단어장 관리 라우트에 쓴다).

    암기·시험·통계처럼 게스트(0)도 쓸 수 있는 기능에는 쓰지 않는다.
    """

    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            return redirect(url_for("auth.login_form", msg="로그인이 필요합니다."))
        return view(*args, **kwargs)

    return wrapper


def admin_required(view):
    """관리자 권한이 있는 계정만 접근을 허용한다."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        user = current_user()
        if user is None:
            return redirect(url_for("auth.login_form", msg="관리자 로그인이 필요합니다."))
        if not user.get("is_admin"):
            abort(403)
        return view(*args, **kwargs)

    return wrapper


@bp.get("/register")
def register_form():
    if current_user():
        return redirect(url_for("index"))
    return render_template(
        "auth/register.html",
        err=request.args.get("err", ""),
        security_questions=auth.SECURITY_QUESTIONS,
    )


@bp.get("/check-username")
def check_username():
    available, message = auth.is_username_available(
        request_db(), request.args.get("username", "")
    )
    return jsonify({"available": available, "message": message})


@bp.post("/register")
def register():
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    password_confirm = request.form.get("password_confirm", "")
    is_public = request.form.get("is_public") == "1"
    security_question = request.form.get("security_question", "")
    security_answer = request.form.get("security_answer", "")

    if password != password_confirm:
        return redirect(url_for("auth.register_form", err="비밀번호 확인이 일치하지 않습니다."))

    try:
        user = auth.register(
            request_db(),
            username,
            password,
            is_public=is_public,
            security_question=security_question,
            security_answer=security_answer,
        )
    except AuthError as e:
        return redirect(url_for("auth.register_form", err=str(e)))

    session["user_id"] = user["id"]
    g.current_user = user
    return redirect(url_for("index"))


@bp.get("/login")
def login_form():
    if current_user():
        return redirect(url_for("index"))
    return render_template(
        "auth/login.html",
        msg=request.args.get("msg", ""),
        err=request.args.get("err", ""),
    )


@bp.post("/login")
def login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    try:
        user = auth.authenticate(request_db(), username, password)
    except AuthError as e:
        return redirect(url_for("auth.login_form", err=str(e)))

    session["user_id"] = user["id"]
    g.current_user = user
    return redirect(url_for("index"))


@bp.post("/logout")
def logout():
    session.pop("user_id", None)
    g.current_user = None
    return redirect(url_for("index"))


@bp.get("/reset-password")
def reset_password_form():
    if current_user():
        return redirect(url_for("index"))
    return render_template(
        "auth/reset_password.html",
        security_questions=auth.SECURITY_QUESTIONS,
        err=request.args.get("err", ""),
    )


@bp.post("/reset-password")
def reset_password():
    username = request.form.get("username", "")
    question = request.form.get("security_question", "")
    answer = request.form.get("security_answer", "")
    new_password = request.form.get("new_password", "")
    new_confirm = request.form.get("new_password_confirm", "")
    if new_password != new_confirm:
        return redirect(url_for("auth.reset_password_form", err="새 비밀번호 확인이 일치하지 않습니다."))
    try:
        auth.reset_password_by_question(request_db(), username, question, answer, new_password)
    except AuthError as e:
        return redirect(url_for("auth.reset_password_form", err=str(e)))
    return redirect(url_for("auth.login_form", msg="비밀번호를 재설정했습니다. 새 비밀번호로 로그인하세요."))


@bp.post("/delete-account")
@login_required
def delete_account():
    uid = current_user_id()
    password = request.form.get("password", "")
    try:
        auth.delete_account(request_db(), uid, password)
    except AuthError as e:
        return redirect(url_for("settings.index", err=str(e)))
    session.pop("user_id", None)
    g.current_user = None
    return redirect(url_for("auth.login_form", msg="회원 탈퇴가 완료되었습니다."))

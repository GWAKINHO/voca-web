#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - 회원 가입·로그인·비밀번호 해시 검증 서비스 (VOCA-FR-041~043)
# 파일 위치: services/auth_service.py

import re
from werkzeug.security import check_password_hash, generate_password_hash

from config import now_iso

USERNAME_RE = re.compile(r"^[A-Za-z0-9가-힣_-]{2,24}$")
MIN_PASSWORD_LEN = 4
MAX_PASSWORD_LEN = 100
SECURITY_QUESTIONS = (
    "가장 기억에 남는 장소는?",
    "어린 시절 별명은?",
    "가장 좋아하는 음식은?",
)


class AuthError(ValueError):
    """회원 가입·로그인 입력 또는 인증 오류."""


class DuplicateUserError(AuthError):
    """이미 존재하는 아이디."""


def normalize_username(username: str) -> str:
    return (username or "").strip().lower()


def is_username_available(conn, username: str) -> tuple[bool, str]:
    """아이디 형식과 중복 여부를 확인해 (사용가능여부, 안내메시지) 를 돌려준다."""
    clean_name = (username or "").strip()
    if not USERNAME_RE.match(clean_name):
        return False, "아이디는 2~24자의 영문·숫자·한글·밑줄(_)·하이픈(-)만 사용할 수 있습니다."
    key = normalize_username(clean_name)
    if conn.execute("SELECT 1 FROM users WHERE username_key = ?", (key,)).fetchone():
        return False, f"이미 사용 중인 아이디입니다: {clean_name}"
    return True, "사용할 수 있는 아이디입니다."


def register(
    conn,
    username: str,
    password: str,
    *,
    is_public: bool = False,
    security_question: str = "",
    security_answer: str = "",
) -> dict:
    """새 계정을 생성하고 비밀번호는 해시로만 저장한다 (VOCA-FR-041, 042)."""
    clean_name = (username or "").strip()
    if not USERNAME_RE.match(clean_name):
        raise AuthError("아이디는 2~24자의 영문·숫자·한글·밑줄(_)·하이픈(-)만 사용할 수 있습니다.")
    raw_pw = password or ""
    if len(raw_pw) < MIN_PASSWORD_LEN or len(raw_pw) > MAX_PASSWORD_LEN:
        raise AuthError(f"비밀번호는 {MIN_PASSWORD_LEN}~{MAX_PASSWORD_LEN}자로 입력하세요.")

    key = normalize_username(clean_name)
    if conn.execute("SELECT 1 FROM users WHERE username_key = ?", (key,)).fetchone():
        raise DuplicateUserError(f"이미 사용 중인 아이디입니다: {clean_name}")

    q = (security_question or "").strip() or None
    a = (security_answer or "").strip().lower()
    a_hash = generate_password_hash(a, method="pbkdf2:sha256") if (q and a) else None

    # 평문 저장 금지: PBKDF2-SHA256 솔트 해시 사용 (VOCA-FR-042)
    pw_hash = generate_password_hash(raw_pw, method="pbkdf2:sha256")
    cur = conn.execute(
        "INSERT INTO users "
        "(username, username_key, password_hash, is_public, security_question, security_answer_hash, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (clean_name, key, pw_hash, 1 if is_public else 0, q, a_hash, now_iso()),
    )
    conn.commit()
    return get_user(conn, cur.lastrowid)


def authenticate(conn, username: str, password: str) -> dict:
    """아이디와 비밀번호를 검증하고 일치하면 사용자 정보를 돌려준다."""
    key = normalize_username(username)
    raw_pw = password or ""
    if not key or not raw_pw:
        raise AuthError("아이디와 비밀번호를 모두 입력하세요.")
    row = conn.execute(
        "SELECT id, username, password_hash, is_public, is_admin, created_at "
        "FROM users WHERE username_key = ?",
        (key,),
    ).fetchone()
    if row is None or not check_password_hash(row["password_hash"], raw_pw):
        raise AuthError("아이디 또는 비밀번호가 올바르지 않습니다.")
    return {
        "id": row["id"],
        "username": row["username"],
        "is_public": bool(row["is_public"]),
        "is_admin": bool(row["is_admin"]),
        "created_at": row["created_at"],
    }


def get_user(conn, user_id: int):
    """user_id 로 사용자 정보를 조회한다. 없으면 None."""
    if not user_id or user_id <= 0:
        return None
    row = conn.execute(
        "SELECT id, username, is_public, is_admin, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "username": row["username"],
        "is_public": bool(row["is_public"]),
        "is_admin": bool(row["is_admin"]),
        "created_at": row["created_at"],
    }


def ensure_admin_account(conn, username: str, password: str) -> None:
    """기본 관리자 계정이 없으면 생성하고, 있으면 is_admin 권한을 보장한다.

    Gunicorn 멀티 워커(--workers 2)가 빈 DB 에서 동시에 기동해도 충돌하지 않도록
    INSERT OR IGNORE 를 사용한다.
    """
    clean_name = (username or "").strip()
    if not clean_name or not password:
        return
    key = normalize_username(clean_name)
    row = conn.execute(
        "SELECT id, is_admin FROM users WHERE username_key = ?", (key,)
    ).fetchone()
    if row is None:
        pw_hash = generate_password_hash(password, method="pbkdf2:sha256")
        conn.execute(
            "INSERT OR IGNORE INTO users "
            "(username, username_key, password_hash, is_public, is_admin, created_at) "
            "VALUES (?, ?, ?, 0, 1, ?)",
            (clean_name, key, pw_hash, now_iso()),
        )
        conn.execute(
            "UPDATE users SET is_admin = 1 WHERE username_key = ? AND is_admin = 0",
            (key,),
        )
        conn.commit()
    elif not row["is_admin"]:
        conn.execute("UPDATE users SET is_admin = 1 WHERE id = ?", (row["id"],))
        conn.commit()


def set_public(conn, user_id: int, is_public: bool) -> bool:
    """사용자의 학습 통계 공개 여부를 변경한다 (VOCA-FR-052)."""
    if not user_id or user_id <= 0:
        raise AuthError("로그인한 사용자만 공개 설정을 변경할 수 있습니다.")
    conn.execute(
        "UPDATE users SET is_public = ? WHERE id = ?",
        (1 if is_public else 0, user_id),
    )
    conn.commit()
    return bool(is_public)


def reset_password_by_question(
    conn, username: str, question: str, answer: str, new_password: str
) -> None:
    """지식기반 보안 질문 답변을 확인한 뒤 비밀번호를 재설정한다."""
    key = normalize_username(username)
    q = (question or "").strip()
    a = (answer or "").strip().lower()
    raw_pw = new_password or ""
    if not key or not q or not a:
        raise AuthError("아이디, 보안 질문, 답변을 모두 입력하세요.")
    if len(raw_pw) < MIN_PASSWORD_LEN or len(raw_pw) > MAX_PASSWORD_LEN:
        raise AuthError(f"새 비밀번호는 {MIN_PASSWORD_LEN}~{MAX_PASSWORD_LEN}자로 입력하세요.")

    row = conn.execute(
        "SELECT id, security_question, security_answer_hash FROM users WHERE username_key = ?",
        (key,),
    ).fetchone()
    if (
        row is None
        or not row["security_question"]
        or not row["security_answer_hash"]
        or row["security_question"] != q
        or not check_password_hash(row["security_answer_hash"], a)
    ):
        raise AuthError("아이디 또는 보안 질문 답변이 일치하지 않습니다.")

    pw_hash = generate_password_hash(raw_pw, method="pbkdf2:sha256")
    conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (pw_hash, row["id"]))
    conn.commit()


def _purge_user_records(conn, user_id: int) -> None:
    """계정과 해당 계정의 모든 개인 학습·시험·설정·별표 이력을 한 트랜잭션으로 삭제한다."""
    try:
        with conn:
            conn.execute("DELETE FROM user_word_stars WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM user_settings WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM exam_attempt WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM study_log WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM plan WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM study_day WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    except Exception:
        conn.rollback()
        raise


def delete_account(conn, user_id: int, password: str) -> None:
    """비밀번호를 재확인한 뒤 계정과 해당 계정의 모든 개인 이력을 한 트랜잭션으로 삭제한다."""
    if not user_id or user_id <= 0:
        raise AuthError("로그인한 사용자만 탈퇴할 수 있습니다.")
    row = conn.execute(
        "SELECT id, password_hash FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if row is None:
        raise AuthError("존재하지 않는 계정입니다.")
    if not check_password_hash(row["password_hash"], password or ""):
        raise AuthError("비밀번호가 일치하지 않습니다.")

    _purge_user_records(conn, user_id)


def delete_user_by_admin(conn, user_id: int) -> str:
    """관리자 권한으로 대상 회원과 모든 개인 이력을 삭제하고 삭제된 아이디를 돌려준다."""
    if not user_id or user_id <= 0:
        raise AuthError("존재하지 않는 사용자입니다.")
    row = conn.execute(
        "SELECT id, username FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if row is None:
        raise AuthError("존재하지 않는 사용자입니다.")
    _purge_user_records(conn, user_id)
    return row["username"]

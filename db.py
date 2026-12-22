#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - SQLite 연결, 테이블 생성·마이그레이션, 요청별 연결 관리
# 파일 위치: db.py

import os
import sqlite3

from config import DB_PATH

SCHEMA_VERSION = 6  # PRAGMA user_version 에 기록한다 (데이터 설계서 §1). v5: 별표·OX 퀴즈 지원

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL,
  username_key TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  is_public INTEGER NOT NULL DEFAULT 0 CHECK (is_public IN (0, 1)),
  is_admin INTEGER NOT NULL DEFAULT 0 CHECK (is_admin IN (0, 1)),
  security_question TEXT,
  security_answer_hash TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS words (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  en TEXT NOT NULL,
  ko TEXT NOT NULL,
  en_key TEXT NOT NULL UNIQUE,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS study_day (
  user_id INTEGER NOT NULL DEFAULT 0,
  day_no INTEGER NOT NULL,
  study_date TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, day_no)
);
CREATE INDEX IF NOT EXISTS idx_study_day_date ON study_day(user_id, study_date);
CREATE TABLE IF NOT EXISTS plan (
  user_id INTEGER NOT NULL DEFAULT 0,
  word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  day_no INTEGER NOT NULL,
  PRIMARY KEY (user_id, word_id),
  FOREIGN KEY (user_id, day_no) REFERENCES study_day(user_id, day_no)
);
CREATE INDEX IF NOT EXISTS idx_plan_day ON plan(user_id, day_no);
CREATE TABLE IF NOT EXISTS study_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL DEFAULT 0,
  word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  day_no INTEGER NOT NULL,
  studied_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_study_word ON study_log(user_id, word_id);
CREATE INDEX IF NOT EXISTS idx_study_day ON study_log(user_id, day_no);
CREATE TABLE IF NOT EXISTS exam_attempt (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  submitted_at TEXT,
  direction TEXT NOT NULL CHECK (direction IN ('en_ko', 'ko_en', 'mixed')),
  total INTEGER NOT NULL,
  correct INTEGER
);
CREATE INDEX IF NOT EXISTS idx_attempt_submitted ON exam_attempt(user_id, submitted_at);
CREATE TABLE IF NOT EXISTS exam_item (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  attempt_id INTEGER NOT NULL REFERENCES exam_attempt(id) ON DELETE CASCADE,
  seq INTEGER NOT NULL,
  word_id INTEGER REFERENCES words(id) ON DELETE SET NULL,
  qtype TEXT NOT NULL CHECK (qtype IN ('short', 'choice', 'ox', 'listening')),
  direction TEXT NOT NULL CHECK (direction IN ('en_ko', 'ko_en')),
  prompt TEXT NOT NULL,
  expected TEXT NOT NULL,
  choices TEXT,
  answer_given TEXT,
  is_correct INTEGER CHECK (is_correct IN (0, 1)),
  answered_at TEXT,
  UNIQUE (attempt_id, seq)
);
CREATE INDEX IF NOT EXISTS idx_item_attempt ON exam_item(attempt_id);
CREATE INDEX IF NOT EXISTS idx_item_word ON exam_item(word_id);
CREATE TABLE IF NOT EXISTS user_settings (
  user_id INTEGER PRIMARY KEY,
  daily_count INTEGER NOT NULL DEFAULT 10,
  review_ratio INTEGER NOT NULL DEFAULT 50,
  review_wrong_count INTEGER NOT NULL DEFAULT 3,
  exam_count INTEGER NOT NULL DEFAULT 10,
  exam_direction TEXT NOT NULL DEFAULT 'en_ko' CHECK (exam_direction IN ('en_ko', 'ko_en', 'mixed')),
  exam_qtypes TEXT NOT NULL DEFAULT 'short,choice',
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_word_stars (
  user_id INTEGER NOT NULL DEFAULT 0,
  word_id INTEGER NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL,
  PRIMARY KEY (user_id, word_id)
);
CREATE INDEX IF NOT EXISTS idx_stars_user ON user_word_stars(user_id);
"""


def _table_columns(conn, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {r[1] for r in rows}


def _migrate_to_v3(conn) -> None:
    """기존 v1/v2 DB 에 user_id 컬럼이 없으면 데이터를 보존하며 v3 스키마로 전환한다."""
    sd_cols = _table_columns(conn, "study_day")
    if not sd_cols or "user_id" in sd_cols:
        return

    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.executescript(
            """
            BEGIN;
            ALTER TABLE study_day RENAME TO _old_study_day;
            ALTER TABLE plan RENAME TO _old_plan;
            ALTER TABLE study_log RENAME TO _old_study_log;
            ALTER TABLE exam_attempt RENAME TO _old_exam_attempt;
            ALTER TABLE exam_item RENAME TO _old_exam_item;
            """
            + SCHEMA
            + """
            INSERT INTO study_day (user_id, day_no, study_date, created_at)
              SELECT 0, day_no, study_date, created_at FROM _old_study_day;
            INSERT INTO plan (user_id, word_id, day_no)
              SELECT 0, word_id, day_no FROM _old_plan;
            INSERT INTO study_log (id, user_id, word_id, day_no, studied_at)
              SELECT id, 0, word_id, day_no, studied_at FROM _old_study_log;
            INSERT INTO exam_attempt (id, user_id, created_at, submitted_at, direction, total, correct)
              SELECT id, 0, created_at, submitted_at, direction, total, correct FROM _old_exam_attempt;
            INSERT INTO exam_item (id, attempt_id, seq, word_id, qtype, direction, prompt, expected, choices, answer_given, is_correct, answered_at)
              SELECT id, attempt_id, seq, word_id, qtype, direction, prompt, expected, choices, answer_given, is_correct, answered_at FROM _old_exam_item;
            DROP TABLE _old_exam_item;
            DROP TABLE _old_exam_attempt;
            DROP TABLE _old_study_log;
            DROP TABLE _old_plan;
            DROP TABLE _old_study_day;
            COMMIT;
            """
        )
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def _has_same_day_unique(conn) -> bool:
    """study_day 에 (user_id, study_date) UNIQUE 가 남아 있는지 본다 (v3 이하)."""
    for idx in conn.execute("PRAGMA index_list(study_day)").fetchall():
        if not idx[2]:  # 두 번째 열: unique 여부
            continue
        cols = [r[2] for r in conn.execute(f"PRAGMA index_info({idx[1]})").fetchall()]
        if cols == ["user_id", "study_date"]:
            return True
    return False


def _migrate_to_v4(conn) -> None:
    """같은 날짜에 여러 일차를 허용하도록 study_day 의 날짜 UNIQUE 를 없앤다 (v4).

    SQLite 는 제약만 따로 지울 수 없으므로 새 테이블로 옮긴다. 데이터는 그대로 보존한다.
    """
    if not _table_columns(conn, "study_day") or not _has_same_day_unique(conn):
        return

    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.executescript(
            """
            BEGIN;
            CREATE TABLE study_day_v4 (
              user_id INTEGER NOT NULL DEFAULT 0,
              day_no INTEGER NOT NULL,
              study_date TEXT NOT NULL,
              created_at TEXT NOT NULL,
              PRIMARY KEY (user_id, day_no)
            );
            INSERT INTO study_day_v4 (user_id, day_no, study_date, created_at)
              SELECT user_id, day_no, study_date, created_at FROM study_day;
            DROP TABLE study_day;
            ALTER TABLE study_day_v4 RENAME TO study_day;
            COMMIT;
            """
        )
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def _migrate_to_v5(conn) -> None:
    """exam_item 의 qtype CHECK 제약에 'ox' 를 추가하고 users 에 보안질문 컬럼을 추가한다 (v5)."""
    user_cols = _table_columns(conn, "users")
    if user_cols:
        if "is_admin" not in user_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0 CHECK (is_admin IN (0, 1))"
            )
        if "security_question" not in user_cols:
            conn.execute("ALTER TABLE users ADD COLUMN security_question TEXT")
        if "security_answer_hash" not in user_cols:
            conn.execute("ALTER TABLE users ADD COLUMN security_answer_hash TEXT")

    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'exam_item'"
    ).fetchone()
    if not row or not row[0] or "'ox'" in row[0]:
        return

    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.executescript(
            """
            BEGIN;
            CREATE TABLE exam_item_v5 (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              attempt_id INTEGER NOT NULL REFERENCES exam_attempt(id) ON DELETE CASCADE,
              seq INTEGER NOT NULL,
              word_id INTEGER REFERENCES words(id) ON DELETE SET NULL,
              qtype TEXT NOT NULL CHECK (qtype IN ('short', 'choice', 'ox', 'listening')),
              direction TEXT NOT NULL CHECK (direction IN ('en_ko', 'ko_en')),
              prompt TEXT NOT NULL,
              expected TEXT NOT NULL,
              choices TEXT,
              answer_given TEXT,
              is_correct INTEGER CHECK (is_correct IN (0, 1)),
              answered_at TEXT,
              UNIQUE (attempt_id, seq)
            );
            INSERT INTO exam_item_v5
              SELECT id, attempt_id, seq, word_id, qtype, direction, prompt, expected,
                     choices, answer_given, is_correct, answered_at
              FROM exam_item;
            DROP TABLE exam_item;
            ALTER TABLE exam_item_v5 RENAME TO exam_item;
            CREATE INDEX IF NOT EXISTS idx_item_attempt ON exam_item(attempt_id);
            CREATE INDEX IF NOT EXISTS idx_item_word ON exam_item(word_id);
            COMMIT;
            """
        )
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def _migrate_to_v6(conn) -> None:
    """exam_item 의 qtype CHECK 제약에 'listening' 을 추가한다 (v6)."""
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'exam_item'"
    ).fetchone()
    if not row or not row[0] or "'listening'" in row[0]:
        return

    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.executescript(
            """
            BEGIN;
            CREATE TABLE exam_item_v6 (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              attempt_id INTEGER NOT NULL REFERENCES exam_attempt(id) ON DELETE CASCADE,
              seq INTEGER NOT NULL,
              word_id INTEGER REFERENCES words(id) ON DELETE SET NULL,
              qtype TEXT NOT NULL CHECK (qtype IN ('short', 'choice', 'ox', 'listening')),
              direction TEXT NOT NULL CHECK (direction IN ('en_ko', 'ko_en')),
              prompt TEXT NOT NULL,
              expected TEXT NOT NULL,
              choices TEXT,
              answer_given TEXT,
              is_correct INTEGER CHECK (is_correct IN (0, 1)),
              answered_at TEXT,
              UNIQUE (attempt_id, seq)
            );
            INSERT INTO exam_item_v6
              SELECT id, attempt_id, seq, word_id, qtype, direction, prompt, expected,
                     choices, answer_given, is_correct, answered_at
              FROM exam_item;
            DROP TABLE exam_item;
            ALTER TABLE exam_item_v6 RENAME TO exam_item;
            CREATE INDEX IF NOT EXISTS idx_item_attempt ON exam_item(attempt_id);
            CREATE INDEX IF NOT EXISTS idx_item_word ON exam_item(word_id);
            COMMIT;
            """
        )
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def get_db(path=None):
    """SQLite 연결을 연다. 외래키 제약을 켜고, 잠금 대기 5초를 설정한다 (아키텍처 §8)."""
    path = path or DB_PATH
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(path, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=None):
    """테이블이 없으면 만든다. 여러 번 실행해도 안전하다 (VOCA-NFR-003)."""
    conn = get_db(path)
    try:
        _migrate_to_v3(conn)
        _migrate_to_v4(conn)
        _migrate_to_v5(conn)
        _migrate_to_v6(conn)
        conn.executescript(SCHEMA)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.commit()
    finally:
        conn.close()


def request_db():
    """요청마다 하나의 연결을 `flask.g` 에 보관해 돌려준다."""
    from flask import g

    if "db" not in g:
        g.db = get_db()
    return g.db


def close_request_db(_exc=None):
    """요청이 끝나면 연결을 닫는다. app.teardown_appcontext 에 등록한다."""
    from flask import g

    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

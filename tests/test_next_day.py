#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - voca-web - '다음 일차 시작' 배정, 하루 여러 일차 허용, v4 마이그레이션 테스트 (VOCA-FR-011)
# 파일 위치: tests/test_next_day.py

import os
import sqlite3
import tempfile
import unittest
from unittest import mock

import app as app_module
import db as db_module
from services import study_service as ss
from services import word_service as ws


def _add_words(conn, n):
    for i in range(1, n + 1):
        ws.add_word(conn, f"word{i:02d}", f"뜻{i}")


class NextDayServiceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.path = os.path.join(self.tmp.name, "next.db")
        db_module.init_db(self.path)
        self.conn = db_module.get_db(self.path)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def _plan_ids(self, day_no):
        rows = self.conn.execute(
            "SELECT word_id FROM plan WHERE day_no = ? ORDER BY word_id", (day_no,)
        ).fetchall()
        return [r["word_id"] for r in rows]

    # 하루 여러 일차: 같은 날 '다음 일차'를 누르면 새 일차가 생긴다
    def test_next_day_same_date_creates_new_day(self):
        _add_words(self.conn, 25)
        self.assertEqual(ss.assign_today(self.conn, "2026-12-02", daily_count=10), 1)
        self.assertEqual(ss.assign_next_day(self.conn, "2026-12-02", daily_count=10), 2)
        self.assertEqual(self._plan_ids(2), list(range(11, 21)))

    # 같은 날 오늘 일차 조회는 가장 최근 일차를 돌려준다
    def test_assign_today_returns_latest_day_of_the_date(self):
        _add_words(self.conn, 25)
        ss.assign_today(self.conn, "2026-12-02", daily_count=10)
        ss.assign_next_day(self.conn, "2026-12-02", daily_count=10)
        self.assertEqual(ss.assign_today(self.conn, "2026-12-02", daily_count=10), 2)

    # 다음 날에는 이전 일차 이후 번호로 배정된다
    def test_next_calendar_day_continues_numbering(self):
        _add_words(self.conn, 25)
        ss.assign_today(self.conn, "2026-12-02", daily_count=10)
        ss.assign_next_day(self.conn, "2026-12-02", daily_count=10)
        self.assertEqual(ss.assign_today(self.conn, "2026-12-03", daily_count=10), 3)

    # 배정할 단어가 없으면 None 이고, 일차가 새로 생기지 않는다
    def test_next_day_returns_none_when_no_words_left(self):
        _add_words(self.conn, 10)
        ss.assign_today(self.conn, "2026-12-02", daily_count=10)
        self.assertIsNone(ss.assign_next_day(self.conn, "2026-12-02", daily_count=10))
        count = self.conn.execute("SELECT COUNT(*) FROM study_day").fetchone()[0]
        self.assertEqual(count, 1)

    # 새 일차의 복습 카드는 직전 일차(같은 날의 1일차)에서 가져온다
    def test_review_uses_previous_day_number(self):
        _add_words(self.conn, 25)
        ss.assign_today(self.conn, "2026-12-02", daily_count=10)
        ss.assign_next_day(self.conn, "2026-12-02", daily_count=10)
        cards = ss.build_cards(self.conn, 2, review_prev_count=5, review_wrong_count=0)
        ids = [c["id"] for c in cards]
        self.assertEqual(ids[:10], list(range(11, 21)))
        self.assertEqual(ids[10:], [1, 2, 3, 4, 5])


class StudyDayMigrationTest(unittest.TestCase):
    """v3 DB(같은 날짜 UNIQUE 있음)를 v4 로 옮겨도 데이터가 남고, 같은 날짜가 허용되는지 확인한다."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.path = os.path.join(self.tmp.name, "v3.db")
        conn = sqlite3.connect(self.path)
        conn.executescript(
            """
            CREATE TABLE study_day (
              user_id INTEGER NOT NULL DEFAULT 0,
              day_no INTEGER NOT NULL,
              study_date TEXT NOT NULL,
              created_at TEXT NOT NULL,
              PRIMARY KEY (user_id, day_no),
              UNIQUE (user_id, study_date)
            );
            INSERT INTO study_day VALUES (0, 1, '2026-12-01', '2026-12-01T09:00:00+09:00');
            """
        )
        conn.commit()
        conn.close()

    def tearDown(self):
        self.tmp.cleanup()

    def test_migration_keeps_rows_and_allows_same_date(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            db_module._migrate_to_v4(conn)
            self.assertFalse(db_module._has_same_day_unique(conn))
            rows = conn.execute("SELECT day_no, study_date FROM study_day").fetchall()
            self.assertEqual([(r["day_no"], r["study_date"]) for r in rows], [(1, "2026-12-01")])
            conn.execute(
                "INSERT INTO study_day (user_id, day_no, study_date, created_at) "
                "VALUES (0, 2, '2026-12-01', 'x')"
            )
            conn.commit()
        finally:
            conn.close()

    def test_migration_is_idempotent(self):
        conn = sqlite3.connect(self.path)
        try:
            db_module._migrate_to_v4(conn)
            db_module._migrate_to_v4(conn)  # 두 번째 실행은 아무 일도 하지 않아야 한다
            count = conn.execute("SELECT COUNT(*) FROM study_day").fetchone()[0]
            self.assertEqual(count, 1)
        finally:
            conn.close()


class NextDayRouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        path = os.path.join(self.tmp.name, "route.db")
        self.patches = [
            mock.patch.object(db_module, "DB_PATH", path),
            mock.patch.object(app_module, "DB_PATH", path),
        ]
        for p in self.patches:
            p.start()
        self.app = app_module.create_app()
        self.client = self.app.test_client()
        self.client.post(
            "/auth/register",
            data={"username": "nextday_user", "password": "pw1234", "password_confirm": "pw1234"},
        )

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_next_day_button_starts_new_day_for_user(self):
        conn = db_module.get_db(db_module.DB_PATH)
        try:
            _add_words(conn, 25)
        finally:
            conn.close()
        self.client.get("/study")  # 오늘 1일차 배정
        r = self.client.post("/study/next-day")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/study", r.headers["Location"])
        self.assertIn("new=1", r.headers["Location"])
        page = self.client.get(r.headers["Location"]).get_data(as_text=True)
        self.assertIn("2일차", page)
        self.assertIn("새 일차 시작", page)
        self.assertNotIn("visibility:hidden", page)  # new=1 이면 표시 칩이 보인다
        # new 가 없으면 같은 자리에 칩을 숨김 상태(visibility:hidden)로 둬서 레이아웃이 밀리지 않는다
        plain = self.client.get("/study").get_data(as_text=True)
        self.assertIn("visibility:hidden", plain)
        self.assertIn("새 일차 시작", plain)

    def test_next_day_with_no_words_shows_message(self):
        r = self.client.post("/study/next-day")
        self.assertEqual(r.status_code, 302)
        self.assertIn("msg=", r.headers["Location"])


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - voca-web - 단어장 관리 라우트 로그인 검사 테스트 (VOCA-FR-041, 단어장 관리 보호)
# 파일 위치: tests/test_login_gate.py

import os
import tempfile
import unittest
from unittest import mock

import app as app_module
import db as db_module


class LoginGateTest(unittest.TestCase):
    def setUp(self):
        # 실제 학습 DB 를 건드리지 않도록 임시 DB 로 바꿔 앱을 만든다
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        path = os.path.join(self.tmp.name, "gate.db")
        self.patches = [
            mock.patch.object(db_module, "DB_PATH", path),
            mock.patch.object(app_module, "DB_PATH", path),
        ]
        for p in self.patches:
            p.start()
        self.app = app_module.create_app()
        self.client = self.app.test_client()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def _assert_login_redirect(self, response):
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/login", response.headers["Location"])

    def test_guest_can_view_shared_word_list(self):
        self.assertEqual(self.client.get("/words").status_code, 200)

    def test_anonymous_is_redirected_on_every_write_route(self):
        self._assert_login_redirect(self.client.post("/words", data={"en": "a", "ko": "b"}))
        self._assert_login_redirect(self.client.post("/words/1/edit", data={"en": "a", "ko": "b"}))
        self._assert_login_redirect(self.client.post("/words/1/delete"))
        self._assert_login_redirect(self.client.post("/words/reset", data={"confirm_text": "초기화"}))

    def test_anonymous_request_writes_nothing(self):
        self.client.post("/words", data={"en": "apple", "ko": "사과"})
        conn = db_module.get_db()
        try:
            count = conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]
        finally:
            conn.close()  # Windows 에서 임시 DB 를 지우려면 연결을 먼저 닫아야 한다
        self.assertEqual(count, 0)

    def test_guest_study_page_stays_open(self):
        # 암기 화면은 게스트도 쓸 수 있어야 한다 (user_id 0 호환)
        self.assertEqual(self.client.get("/study").status_code, 200)

    def test_logged_in_user_can_open_words_page(self):
        self.client.post(
            "/auth/register",
            data={"username": "tester", "password": "pw12345!", "password_confirm": "pw12345!"},
        )
        self.assertEqual(self.client.get("/words").status_code, 200)


if __name__ == "__main__":
    unittest.main()

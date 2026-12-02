#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - voca-web - 시험 결과 QR 코드 라우트와 열람 권한 테스트 (VOCA-FR-063)
# 파일 위치: tests/test_exam_qr.py

import os
import tempfile
import unittest
from unittest import mock

import app as app_module
import db as db_module
from routes.exam import _result_summary as exam_qr_summary
from services import exam_service as es
from services import qr_service
from services import word_service as ws


def _user_id(path, username):
    conn = db_module.get_db(path)
    try:
        row = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        return row["id"]
    finally:
        conn.close()


class QrServiceTest(unittest.TestCase):
    def test_make_svg_returns_svg_bytes(self):
        data = qr_service.make_svg("http://localhost/exam/1/result")
        self.assertIn(b"<svg", data)


class ExamQrRouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.path = os.path.join(self.tmp.name, "qr.db")
        self.patches = [
            mock.patch.object(db_module, "DB_PATH", self.path),
            mock.patch.object(app_module, "DB_PATH", self.path),
        ]
        for p in self.patches:
            p.start()
        self.app = app_module.create_app()
        self.client = self.app.test_client()

        # 단어 10개와 '내 계정'의 제출된 시험 1회를 만든다
        self.client.post(
            "/auth/register",
            data={"username": "owner", "password": "pw12345!", "password_confirm": "pw12345!"},
        )
        conn = db_module.get_db(self.path)
        try:
            for i in range(10):
                ws.add_word(conn, f"word{i:02d}", f"뜻{i}")
            self.uid = _user_id(self.path, "owner")
            self.attempt_id = es.create_attempt(conn, 5, "en_ko", ["short"], user_id=self.uid)
            conn.execute(
                "UPDATE exam_attempt SET submitted_at = '2026-12-02T10:00:00+09:00' WHERE id = ?",
                (self.attempt_id,),
            )
            conn.commit()
        finally:
            conn.close()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_logged_out_is_redirected_to_login(self):
        self.client.post("/auth/logout")
        r = self.client.get(f"/exam/{self.attempt_id}/qr")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/auth/login", r.headers["Location"])

    def test_owner_gets_svg_qr(self):
        r = self.client.get(f"/exam/{self.attempt_id}/qr")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, "image/svg+xml")
        self.assertIn(b"<svg", r.data)

    def test_other_user_gets_404(self):
        other = self.app.test_client()
        other.post(
            "/auth/register",
            data={"username": "other", "password": "pw12345!", "password_confirm": "pw12345!"},
        )
        r = other.get(f"/exam/{self.attempt_id}/qr")
        self.assertEqual(r.status_code, 404)

    def test_result_page_shows_qr_for_logged_in_owner(self):
        page = self.client.get(f"/exam/{self.attempt_id}/result").get_data(as_text=True)
        self.assertIn(f"/exam/{self.attempt_id}/qr", page)
        self.assertIn("휴대폰으로 결과 보기", page)
        self.assertIn("맞은 문항", page)  # QR 아래 점수 글자
        self.assertIn("보이스 쉴드", page)  # QR 안내 문구

    def test_summary_text_has_score_without_address(self):
        conn = db_module.get_db(self.path)
        try:
            attempt = es.get_attempt(conn, self.attempt_id, user_id=self.uid)
        finally:
            conn.close()
        text = exam_qr_summary(attempt)
        self.assertIn("SmartVoca 시험 결과", text)
        self.assertIn("2026-12-02 10:00", text)
        self.assertRegex(text, r"맞은 문항 \d+ / 5 \(\d+%\)")
        self.assertNotIn("http", text)

    def test_result_page_hides_qr_for_guest(self):
        guest = self.app.test_client()
        conn = db_module.get_db(self.path)
        try:
            guest_attempt = es.create_attempt(conn, 5, "en_ko", ["short"], user_id=0)
            conn.execute(
                "UPDATE exam_attempt SET submitted_at = '2026-12-02T10:00:00+09:00' WHERE id = ?",
                (guest_attempt,),
            )
            conn.commit()
        finally:
            conn.close()
        page = guest.get(f"/exam/{guest_attempt}/result").get_data(as_text=True)
        self.assertNotIn("휴대폰으로 결과 보기", page)


if __name__ == "__main__":
    unittest.main()

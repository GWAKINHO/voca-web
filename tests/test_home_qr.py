#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - voca-web - 첫 화면 외부 링크 QR 코드 라우트 테스트
# 파일 위치: tests/test_home_qr.py

import os
import tempfile
import unittest
from unittest import mock

import app as app_module
import db as db_module


class HomeQrTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        path = os.path.join(self.tmp.name, "home.db")
        self.patches = [
            mock.patch.object(db_module, "DB_PATH", path),
            mock.patch.object(app_module, "DB_PATH", path),
        ]
        for p in self.patches:
            p.start()
        self.client = app_module.create_app().test_client()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_home_shows_both_links_and_qr_images(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("https://www.ict.ac.kr/home/main", page)
        self.assertIn("https://www.ict.ac.kr/board/detail/notice/1763", page)
        self.assertIn("/home-qr/ict", page)
        self.assertIn("/home-qr/scholarship", page)
        self.assertIn("보이스 쉴드", page)  # QR 접속 안내 문구

    def test_known_keys_return_svg(self):
        for key in ("ict", "scholarship"):
            r = self.client.get(f"/home-qr/{key}")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.mimetype, "image/svg+xml")
            self.assertIn(b"<svg", r.data)

    def test_unknown_key_is_404(self):
        self.assertEqual(self.client.get("/home-qr/unknown").status_code, 404)


if __name__ == "__main__":
    unittest.main()

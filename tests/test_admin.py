#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-09 - voca-web - 관리자 계정 전용 /admin 접근 제어 테스트

import os
import tempfile
import unittest

import app as app_module
from config import ADMIN_PASSWORD, ADMIN_USERNAME
from db import init_db


class AdminTest(unittest.TestCase):
    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        init_db(self.db_path)
        self.orig_db_path = app_module.DB_PATH
        app_module.DB_PATH = self.db_path
        import db as db_mod
        self.orig_mod_db = db_mod.DB_PATH
        db_mod.DB_PATH = self.db_path
        self.app = app_module.create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        import db as db_mod
        app_module.DB_PATH = self.orig_db_path
        db_mod.DB_PATH = self.orig_mod_db
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_admin_access_control(self):
        # 1. 비로그인 시 로그인 페이지로 리다이렉트
        res_anon = self.client.get("/admin", follow_redirects=False)
        self.assertEqual(res_anon.status_code, 302)
        self.assertIn("/auth/login", res_anon.location)

        # 2. 일반 회원 로그인 시 403 차단
        self.client.post(
            "/auth/register",
            data={"username": "normal_user", "password": "pw1234", "password_confirm": "pw1234"},
        )
        res_user = self.client.get("/admin")
        self.assertEqual(res_user.status_code, 403)
        self.client.post("/auth/logout")

        # 3. 관리자 계정 로그인 시 200 허용
        self.client.post(
            "/auth/login",
            data={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
        )
        res_admin = self.client.get("/admin")
        self.assertEqual(res_admin.status_code, 200)
        self.assertIn("관리자 운영 콘솔", res_admin.get_data(as_text=True))

        # 4. 다른 회원에게 관리자 권한 부여/해제, 통계 공개 토글, 비밀번호 초기화, 4탭 조회
        res_toggle = self.client.post("/admin/users/2/toggle-admin", follow_redirects=True)
        self.assertEqual(res_toggle.status_code, 200)
        self.assertIn("관리자 부여", res_toggle.get_data(as_text=True))

        res_pub = self.client.post("/admin/users/2/toggle-public", follow_redirects=True)
        self.assertEqual(res_pub.status_code, 200)
        self.assertIn("통계 공개", res_pub.get_data(as_text=True))

        res_pw = self.client.post("/admin/users/2/reset-pw", follow_redirects=True)
        self.assertEqual(res_pw.status_code, 200)
        self.assertIn("temp1234", res_pw.get_data(as_text=True))

        for t in ("overview", "users", "words", "exams"):
            self.assertEqual(self.client.get(f"/admin?tab={t}").status_code, 200)


if __name__ == "__main__":
    unittest.main()

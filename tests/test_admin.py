#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-09 - voca-web - 관리자 모드 전환 및 관리자 대시보드 테스트

import os
import tempfile
import unittest

import app as app_module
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

    def test_admin_toggle_and_dashboard(self):
        res = self.client.get("/admin")
        self.assertEqual(res.status_code, 200)
        self.assertIn("관리자 대시보드", res.get_data(as_text=True))

        t1 = self.client.post("/admin/toggle", follow_redirects=False)
        self.assertEqual(t1.status_code, 302)
        self.assertTrue(t1.location.endswith("/admin"))

        t2 = self.client.post("/admin/toggle", follow_redirects=False)
        self.assertEqual(t2.status_code, 302)
        self.assertTrue(t2.location.endswith("/"))


if __name__ == "__main__":
    unittest.main()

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

    def test_anonymous_is_redirected_on_main_pages_and_write_routes(self):
        self._assert_login_redirect(self.client.get("/words"))
        self._assert_login_redirect(self.client.get("/study"))
        self._assert_login_redirect(self.client.get("/exam/new"))
        self._assert_login_redirect(self.client.get("/stats"))
        self._assert_login_redirect(self.client.get("/ranking"))
        self._assert_login_redirect(self.client.get("/settings"))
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

    def test_anonymous_can_view_landing_and_auth_pages(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/auth/login").status_code, 200)
        self.assertEqual(self.client.get("/auth/register").status_code, 200)

    def test_logged_in_user_can_open_words_and_study_pages(self):
        self.client.post(
            "/auth/register",
            data={"username": "tester", "password": "pw12345!", "password_confirm": "pw12345!"},
        )
        self.assertEqual(self.client.get("/words").status_code, 200)
        self.assertEqual(self.client.get("/study").status_code, 200)

    def test_faq_layout_splits_between_guest_and_logged_in(self):
        guest_html = self.client.get("/").get_data(as_text=True)
        self.assertIn("06 · FAQ 01", guest_html)
        self.assertIn("10 · FAQ 05", guest_html)
        self.assertIn("11 · FAQ 06", guest_html)
        self.assertIn("12 · FAQ 07", guest_html)
        self.assertIn("showcase-ex-ko-toggle", guest_html)
        self.assertIn("inline-code-pill", guest_html)
        self.assertIn("demo-cello-scope", guest_html)
        self.assertIn("4종 시험", guest_html)
        # 04번 모바일 쇼케이스는 라이트 모드 밝은 배경 지원(showcase-mobile-ux)
        self.assertIn("showcase-mobile-ux", guest_html)

        self.client.post(
            "/auth/register",
            data={"username": "faq_user", "password": "pw12345!", "password_confirm": "pw12345!"},
        )
        user_html = self.client.get("/").get_data(as_text=True)
        # 이슈 #73: 로그인 후에는 대형 쇼케이스 대신 7단 하단 접이식 아코디언 FAQ 복원
        self.assertNotIn("06 · FAQ 01", user_html)
        self.assertIn('id="home-faq"', user_html)
        self.assertIn("자주 묻는 질문", user_html)
        self.assertEqual(user_html.count('<details class="faq-item">'), 5)
        self.assertIn("showcase-offline-tts", user_html)
        self.assertIn("demo-theme-btn", user_html)

    def test_cellophane_restored_on_words_with_korean_labels_and_outer_controls(self):
        self.client.post(
            "/auth/register",
            data={"username": "cello_user", "password": "pw12345!", "password_confirm": "pw12345!"},
        )
        self.client.post("/words", data={"en": "resilient", "ko": "회복력 있는"})

        for path in ("/", "/words"):
            html = self.client.get(path).get_data(as_text=True)
            self.assertIn('data-cellophane-scope="words"', html)
            self.assertIn("cello-head-controls", html)
            self.assertIn("data-cello-dock-tab", html)
            self.assertIn("data-cello-opacity-toggle", html)
            # 상단 우측 컨트롤 순서: 색깔 3개 -> 진하게/연하게 -> 우측 열기/접기 버튼
            pos_colors = html.index("cello-head-colors")
            pos_opacity = html.index("data-cello-opacity-toggle")
            pos_toggle = html.index("data-cello-dock-tab")
            self.assertTrue(pos_colors < pos_opacity < pos_toggle)
            # 신규① 4방향 외곽 원형 화살표 확인
            self.assertIn('data-cello-step="shrink"', html)
            self.assertIn('data-cello-step="grow"', html)
            self.assertIn('data-cello-target="en"', html)
            self.assertIn('data-cello-target="ko"', html)
            for color in ("red", "green", "blue"):
                self.assertIn(f'data-cello-color="{color}"', html)
            for lbl in ("열기", "진하게"):
                self.assertIn(lbl, html)
            # 기존 고정 우측 도크(cello-dock) 및 9버튼 팬아웃 미사용 확인
            self.assertNotIn('class="cello-dock"', html)
            self.assertNotIn("cello-radial-menu", html)

        # /study 한눈에 보기는 기존 🙈 토글 유지 (셀로판 스코프 미적용) 및 예문 해석 들춰보기 확인
        study_html = self.client.get("/study").get_data(as_text=True)
        self.assertNotIn("data-cellophane-scope", study_html)
        self.assertIn("card-ex-ko-toggle", study_html)
        self.assertIn("해석 들춰보기", study_html)

    def test_listening_exam_and_ox_settings(self):
        self.client.post(
            "/auth/register",
            data={"username": "listen_user", "password": "pw12345!", "password_confirm": "pw12345!"},
        )
        self.client.post("/words/seed-sample")
        # 설정에서 OX + 듣기 기본값 저장 가능 확인
        save_res = self.client.post(
            "/settings",
            data={
                "daily_count": "10",
                "review_ratio": "50",
                "review_wrong_count": "3",
                "exam_count": "5",
                "exam_direction": "en_ko",
                "exam_qtypes": ["ox", "listening"],
            },
            follow_redirects=True,
        )
        self.assertEqual(save_res.status_code, 200)
        # 듣기 시험 출제 및 풀이 화면 확인
        exam_res = self.client.post(
            "/exam",
            data={"count": "3", "direction": "en_ko", "qtype": ["listening"], "scope": "all"},
            follow_redirects=True,
        )
        self.assertEqual(exam_res.status_code, 200)
        html = exam_res.get_data(as_text=True)
        self.assertIn("듣기 시험", html)
        self.assertIn("listen-play-btn", html)

    def test_seed_sample_words_and_study_review_again_loop(self):
        self.client.post(
            "/auth/register",
            data={"username": "loop_user", "password": "pw12345!", "password_confirm": "pw12345!"},
        )
        # 20개 샘플 등록 (중복 호출 시 추가 0개)
        res = self.client.post("/words/seed-sample", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn("20개", res.get_data(as_text=True))

        res2 = self.client.post("/words/seed-sample", follow_redirects=True)
        self.assertIn("이미 모두 등록", res2.get_data(as_text=True))

        # 오늘 암기 첫 카드에서 '다시 보기' 선택 시 세션 끝 복습 대기열에 추가되어 total + 1
        first_html = self.client.get("/study").get_data(as_text=True)
        self.assertIn("다시 보기", first_html)
        conn = db_module.get_db()
        try:
            wid = conn.execute("SELECT id FROM words ORDER BY id LIMIT 1").fetchone()["id"]
        finally:
            conn.close()
        again_res = self.client.post("/study/again", data={"word_id": wid, "i": 0}, follow_redirects=True)
        self.assertEqual(again_res.status_code, 200)
        self.assertIn("2 / 11", again_res.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-22 - voca-web - 로그인 후 홈 3단 핵심 루틴 개편 테스트 (이슈 #71)
# 파일 위치: tests/test_home_routine.py

import os
import tempfile
import unittest
from unittest import mock

import app as app_module
import db as db_module


class HomeRoutineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        path = os.path.join(self.tmp.name, "home_routine.db")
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
            data={"username": "routine_user", "password": "pw12345!", "password_confirm": "pw12345!"},
        )

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_logged_in_home_removes_duplicate_six_cards_and_shows_empty_sample_button(self):
        html = self.client.get("/").get_data(as_text=True)
        # 중복 6개 기능 카드 제거 확인
        self.assertNotIn("home-logged-grid", html)
        self.assertNotIn("feature-card", html)
        # 1~4단 구성 요소 확인
        self.assertIn("STEP 1 · 나의 학습 대시보드", html)
        self.assertIn("STEP 2 · 오늘 암기 바로 하기", html)
        self.assertIn("STEP 3 · 빠른 단어 시험 시작", html)
        self.assertIn("자주 묻는 질문", html)
        # 단어 0개 시 샘플 20단어 버튼 안내 확인
        self.assertIn("필수 20단어 샘플 넣고 시작하기", html)
        self.assertIn('name="next" value="home"', html)
        # 홈에서는 전역 Space 단축키 충돌 방지
        self.assertNotIn("e.code === 'Space'", html)

    def test_seed_sample_from_home_redirects_back_to_home_and_renders_widgets(self):
        res = self.client.post("/words/seed-sample", data={"next": "home"}, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn("#home-study", res.headers["Location"])

        html = self.client.get("/").get_data(as_text=True)
        # 2단 플래시카드 위젯 확인
        self.assertIn("home-flashcard-box", html)
        self.assertIn("abandon", html)
        self.assertIn("🔁 다시 보기", html)
        self.assertIn("✓ Pass", html)
        self.assertIn("hs-star-btn", html)
        # 3단 빠른 단어 시험 위젯 확인 (문제 수·범위·방향·형식 이모지)
        self.assertIn("home-exam-form", html)
        for token in ("🇺🇸➜🇰🇷", "🇰🇷➜🇺🇸", "🔀", "🔢", "⌨️", "⭕❌", "🎧", "시험 시작 →"):
            self.assertIn(token, html)

    def test_home_async_study_next_again_nextday_and_state(self):
        self.client.post("/words/seed-sample", data={"next": "home"})
        # 초기 상태 조회
        st_res = self.client.get("/study/state?i=0", headers={"X-Requested-With": "fetch"})
        self.assertEqual(st_res.status_code, 200)
        st_data = st_res.get_json()
        self.assertEqual(st_data["state"], "card")
        self.assertEqual(st_data["day_no"], 1)
        self.assertEqual(st_data["total"], 10)
        first_id = st_data["card"]["id"]

        # 🔁 다시 보기(fetch) -> total 이 11로 증가하고 다음 카드로 이동
        again_res = self.client.post(
            "/study/again",
            data={"word_id": first_id, "i": 0},
            headers={"X-Requested-With": "fetch"},
        )
        self.assertEqual(again_res.status_code, 200)
        again_data = again_res.get_json()
        self.assertEqual(again_data["state"], "card")
        self.assertEqual(again_data["i"], 1)
        self.assertEqual(again_data["total"], 11)

        # 다음 카드(fetch) -> 암기 기록이 DB 및 dashboard 요약에 반영됨
        second_id = again_data["card"]["id"]
        next_res = self.client.post(
            "/study/next",
            data={"word_id": second_id, "i": 1},
            headers={"X-Requested-With": "fetch"},
        )
        self.assertEqual(next_res.status_code, 200)
        next_data = next_res.get_json()
        self.assertEqual(next_data["i"], 2)
        self.assertEqual(next_data["dashboard"]["studied_words"], 1)

        # 다음 일차 시작(fetch) -> 2일차 배정
        nd_res = self.client.post("/study/next-day", headers={"X-Requested-With": "fetch"})
        self.assertEqual(nd_res.status_code, 200)
        nd_data = nd_res.get_json()
        self.assertTrue(nd_data["ok"])
        self.assertTrue(nd_data["new_day"])
        self.assertEqual(nd_data["day_no"], 2)
        self.assertEqual(nd_data["state"], "card")

    def test_home_quick_exam_form_submits_to_exam_create(self):
        self.client.post("/words/seed-sample", data={"next": "home"})
        res = self.client.post(
            "/exam",
            data={
                "count": "5",
                "scope": "all",
                "direction": "mixed",
                "qtype": ["choice", "listening"],
            },
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)
        self.assertIn("시험 풀이", html)
        self.assertIn("5문항", html)


if __name__ == "__main__":
    unittest.main()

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

    def test_logged_in_home_has_seven_scrollspy_sections_with_cellophane_and_faq(self):
        html = self.client.get("/").get_data(as_text=True)
        # 중복 6개 기능 카드 제거 확인
        self.assertNotIn("home-logged-grid", html)
        self.assertNotIn("feature-card", html)
        # 이슈 #73·#61: 원페이지 단어 목록 셀로판지(4방향 외곽 화살표 + 헤더 색/농도/토글) 및 하단 아코디언 FAQ 복원 확인
        self.assertIn('data-cellophane-scope="words"', html)
        self.assertIn("cello-edge-arrow", html)
        self.assertIn("cello-head-controls", html)
        self.assertIn("prefs-audio-card", html)
        self.assertIn("prefs-audio-btn", html)
        self.assertIn('id="home-faq"', html)
        self.assertIn("자주 묻는 질문", html)
        self.assertEqual(html.count('<details class="faq-item">'), 5)
        # 7개 원페이지 섹션 순서 및 Scroll Spy 속성 확인 (FAQ 는 7단 아래, 푸터 위 배치)
        self.assertIn("data-home-scrollspy", html)
        section_ids = [
            'id="sec-home"',
            'id="sec-study"',
            'id="sec-exam"',
            'id="sec-stats"',
            'id="sec-ranking"',
            'id="sec-words"',
            'id="sec-settings"',
            'id="home-faq"',
            'class="home-footer"',
        ]
        positions = [html.index(sid) for sid in section_ids]
        self.assertEqual(positions, sorted(positions))
        for key in ("home", "study", "exam", "stats", "ranking", "words", "settings"):
            self.assertIn(f'data-nav-section="{key}"', html)
            self.assertIn(f'data-nav-target="{key}"', html)
        # 이슈 #74·#75: 상단 탭 슬라이딩 인디케이터 + 1·3·5 1화면 맞춤 + 2단계 컴팩트 + 4·6·7 원형 화살표 펼치기
        self.assertIn("top-nav-indicator", html)
        for vp_id in ("sec-home", "sec-exam", "sec-ranking"):
            self.assertIn(f'class="home-section is-viewport-fit" id="{vp_id}"', html)
        self.assertIn('class="home-section" id="sec-study"', html)
        for col_id in ("sec-stats", "sec-words", "sec-settings"):
            self.assertIn(f'class="home-section is-collapsible" id="{col_id}"', html)
        self.assertEqual(html.count("expand-circle-btn"), 3)
        # 5단계 아바타 원 제거, 6단계 2+4+2 확대 클래스, 7단계 단차 정렬 클래스 확인
        self.assertNotIn("avatar-circle", html)
        self.assertIn("words-tool-wide", html)
        self.assertIn("words-filter-wide", html)
        self.assertIn("words-search-wide", html)
        self.assertIn("words-filter-row", html)
        self.assertIn("words-search-form", html)
        self.assertIn("prefs-label-row", html)
        self.assertIn("prefs-tile-eq", html)
        # 단어 0개 시 샘플 20단어 버튼 안내 및 Space 키 충돌 방지 확인
        self.assertIn("필수 20단어 샘플 넣고 시작하기", html)
        self.assertIn('name="next" value="home_study"', html)
        self.assertNotIn("e.code === 'Space'", html)

    def test_seed_sample_from_home_redirects_back_to_home_and_renders_widgets(self):
        res = self.client.post("/words/seed-sample", data={"next": "home_study"}, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn("#sec-study", res.headers["Location"])

        # 홈 단어 목록/설정 폼 제출 시 홈 섹션 앵커로 복귀 확인
        w_res = self.client.post(
            "/words",
            data={"en": "zenith", "ko": "정점", "next": "home_words"},
            follow_redirects=False,
        )
        self.assertEqual(w_res.status_code, 302)
        self.assertIn("#sec-words", w_res.headers["Location"])

        s_res = self.client.post(
            "/settings/reset",
            data={"next": "home_settings"},
            follow_redirects=False,
        )
        self.assertEqual(s_res.status_code, 302)
        self.assertIn("#sec-settings", s_res.headers["Location"])

        html = self.client.get("/").get_data(as_text=True)
        # 2단 플래시카드 위젯 확인 (예문·해석 들춰보기·SVG 스피커·확대 액션 버튼 포함)
        self.assertIn("home-flashcard-box", html)
        self.assertIn("abandon", html)
        self.assertIn("Never abandon your dreams", html)
        self.assertIn("hs-ex-ko-toggle", html)
        self.assertIn("해석 들춰보기", html)
        self.assertIn("tts-svg-btn", html)
        self.assertIn("study-act-btn", html)
        self.assertIn("🔁 다시 보기", html)
        self.assertIn("✓ Pass", html)
        self.assertIn("hs-star-btn", html)
        # 3단 빠른 단어 시험 위젯 확인 (문제 수·범위·방향·형식 이모지)
        self.assertIn("home-exam-form", html)
        for token in ("dir-pair", "dir-arrow", "🇺🇸", "🇰🇷", "➜", "🔀", "🔢", "✍️", "⭕❌", "🎧", "시험 시작 →"):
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
        self.assertTrue(st_data["card"]["example_en"])
        self.assertTrue(st_data["card"]["example_ko"])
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


    def test_step2_examples_are_varied_for_high_frequency_and_custom_words(self):
        from services.study_service import get_example

        ex_req = get_example("require", "요구하다")
        ex_tech = get_example("technology", "과학기술")
        ex_custom_v = get_example("organize", "정리하다")
        ex_custom_adj = get_example("practical", "실용적인")
        ex_custom_n = get_example("milestone", "이정표")

        for ex in (ex_req, ex_tech, ex_custom_v, ex_custom_adj, ex_custom_n):
            self.assertNotIn("Try using", ex["en"])
            self.assertTrue(ex["en"])
            self.assertTrue(ex["ko"])
        self.assertNotEqual(ex_req["en"], ex_tech["en"])
        self.assertIn("require", ex_req["en"].lower())
        self.assertIn("technology", ex_tech["en"].lower())


if __name__ == "__main__":
    unittest.main()

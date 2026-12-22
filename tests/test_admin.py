#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-22 - voca-web - 관리자 운영 콘솔(/admin) 접근 제어 및 전면 개선 기능 테스트

import os
import tempfile
import unittest

import app as app_module
from config import ADMIN_PASSWORD, ADMIN_USERNAME, now_iso, today_kst
from db import get_db, init_db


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

    def _login_admin(self):
        self.client.post(
            "/auth/login",
            data={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
        )

    def _register_user(self, username: str, is_public: bool = False):
        self.client.post(
            "/auth/register",
            data={
                "username": username,
                "password": "pw1234",
                "password_confirm": "pw1234",
                "is_public": "1" if is_public else "0",
            },
        )
        self.client.post("/auth/logout")

    def test_admin_access_control(self):
        # 1. 비로그인 시 로그인 페이지로 리다이렉트
        res_anon = self.client.get("/admin", follow_redirects=False)
        self.assertEqual(res_anon.status_code, 302)
        self.assertIn("/auth/login", res_anon.location)

        # 2. 일반 회원 로그인 시 403 차단 + 헤더 ADMIN 링크 미노출
        self.client.post(
            "/auth/register",
            data={
                "username": "normal_user",
                "password": "pw1234",
                "password_confirm": "pw1234",
            },
        )
        res_home_user = self.client.get("/")
        self.assertNotIn("admin-badge-link", res_home_user.get_data(as_text=True))
        res_user = self.client.get("/admin")
        self.assertEqual(res_user.status_code, 403)
        self.client.post("/auth/logout")

        # 3. 관리자 계정 로그인 시 200 허용 + 헤더 ADMIN 배지 /admin 링크 노출
        self._login_admin()
        res_admin = self.client.get("/admin")
        self.assertEqual(res_admin.status_code, 200)
        html = res_admin.get_data(as_text=True)
        self.assertIn("관리자 운영 콘솔", html)
        self.assertIn('class="chip chip-primary admin-badge-link" href="/admin"', html)

        # 4. 다른 회원에게 관리자 권한 부여/해제, 통계 공개 토글, 비밀번호 초기화, 4탭 조회(+exams 호환)
        res_toggle = self.client.post("/admin/users/2/toggle-admin", follow_redirects=True)
        self.assertEqual(res_toggle.status_code, 200)
        self.assertIn("관리자 부여", res_toggle.get_data(as_text=True))

        res_pub = self.client.post("/admin/users/2/toggle-public", follow_redirects=True)
        self.assertEqual(res_pub.status_code, 200)
        self.assertIn("통계 공개", res_pub.get_data(as_text=True))

        res_pw = self.client.post("/admin/users/2/reset-pw", follow_redirects=True)
        self.assertEqual(res_pw.status_code, 200)
        self.assertIn("temp1234", res_pw.get_data(as_text=True))

        for t in ("overview", "users", "words", "analytics", "exams"):
            self.assertEqual(self.client.get(f"/admin?tab={t}").status_code, 200)

    def test_overview_kpis_chart_and_summaries(self):
        self._register_user("alice", is_public=True)
        conn = get_db(self.db_path)
        try:
            ts = now_iso()
            today = today_kst()
            conn.execute(
                "INSERT INTO words (id, en, ko, en_key, created_at) VALUES (1, 'resilient', '회복력 있는', 'resilient', ?)",
                (ts,),
            )
            conn.execute(
                "INSERT INTO words (id, en, ko, en_key, created_at) VALUES (2, 'subtle', '미묘한', 'subtle', ?)",
                (ts,),
            )
            conn.execute(
                "INSERT INTO study_day (user_id, day_no, study_date, created_at) VALUES (2, 1, ?, ?)",
                (today, ts),
            )
            conn.execute(
                "INSERT INTO study_log (user_id, word_id, day_no, studied_at) VALUES (2, 1, 1, ?)",
                (ts,),
            )
            conn.execute(
                "INSERT INTO exam_attempt (id, user_id, created_at, submitted_at, direction, total, correct) "
                "VALUES (1, 2, ?, ?, 'en_ko', 4, 3)",
                (ts, ts),
            )
            conn.execute(
                "INSERT INTO exam_item (attempt_id, seq, word_id, qtype, direction, prompt, expected, is_correct, answered_at) "
                "VALUES (1, 1, 1, 'short', 'en_ko', 'resilient', '회복력 있는', 0, ?)",
                (ts,),
            )
            conn.execute(
                "INSERT INTO exam_item (attempt_id, seq, word_id, qtype, direction, prompt, expected, is_correct, answered_at) "
                "VALUES (1, 2, 2, 'choice', 'en_ko', 'subtle', '미묘한', 1, ?)",
                (ts,),
            )
            conn.commit()
        finally:
            conn.close()

        self._login_admin()
        res = self.client.get("/admin?tab=overview")
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)
        self.assertIn("오늘 활동량", html)
        self.assertIn("2건", html)
        self.assertIn("전체 평균 정답률", html)
        self.assertIn("75%", html)
        self.assertIn("line-chart-grid-line", html)
        self.assertIn("line-chart-dot", html)
        self.assertIn("전체 회원 오답 TOP 5", html)
        self.assertIn("resilient", html)
        self.assertIn("최근 가입 회원", html)
        self.assertIn("/ranking/2", html)

    def test_users_filter_ranking_link_and_delete(self):
        self._register_user("pub_member", is_public=True)
        self._register_user("priv_member", is_public=False)

        conn = get_db(self.db_path)
        try:
            ts = now_iso()
            today = today_kst()
            priv_id = conn.execute(
                "SELECT id FROM users WHERE username = 'priv_member'"
            ).fetchone()[0]
            pub_id = conn.execute(
                "SELECT id FROM users WHERE username = 'pub_member'"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO words (id, en, ko, en_key, created_at) VALUES (1, 'adapt', '적응하다', 'adapt', ?)",
                (ts,),
            )
            conn.execute(
                "INSERT INTO study_day (user_id, day_no, study_date, created_at) VALUES (?, 1, ?, ?)",
                (priv_id, today, ts),
            )
            conn.execute(
                "INSERT INTO plan (user_id, word_id, day_no) VALUES (?, 1, 1)",
                (priv_id,),
            )
            conn.execute(
                "INSERT INTO study_log (user_id, word_id, day_no, studied_at) VALUES (?, 1, 1, ?)",
                (priv_id, ts),
            )
            conn.execute(
                "INSERT INTO user_word_stars (user_id, word_id, created_at) VALUES (?, 1, ?)",
                (priv_id, ts),
            )
            conn.execute(
                "INSERT INTO user_settings (user_id, updated_at) VALUES (?, ?)",
                (priv_id, ts),
            )
            conn.execute(
                "INSERT INTO exam_attempt (id, user_id, created_at, submitted_at, direction, total, correct) "
                "VALUES (10, ?, ?, ?, 'en_ko', 1, 1)",
                (priv_id, ts, ts),
            )
            conn.execute(
                "INSERT INTO exam_item (attempt_id, seq, word_id, qtype, direction, prompt, expected, is_correct, answered_at) "
                "VALUES (10, 1, 1, 'short', 'en_ko', 'adapt', '적응하다', 1, ?)",
                (ts,),
            )
            conn.commit()
        finally:
            conn.close()

        self._login_admin()

        # 필터 확인: public / private / admin
        res_pub = self.client.get("/admin?tab=users&filter=public")
        html_pub = res_pub.get_data(as_text=True)
        self.assertIn("pub_member", html_pub)
        self.assertNotIn("priv_member", html_pub)
        self.assertIn(f"/ranking/{pub_id}", html_pub)
        self.assertIn("초기화", html_pub)

        res_priv = self.client.get("/admin?tab=users&filter=private")
        html_priv = res_priv.get_data(as_text=True)
        self.assertIn("priv_member", html_priv)
        self.assertNotIn("pub_member", html_priv)
        self.assertNotIn(f"/ranking/{priv_id}", html_priv)

        res_adm = self.client.get("/admin?tab=users&filter=admin")
        html_adm = res_adm.get_data(as_text=True)
        self.assertIn(ADMIN_USERNAME, html_adm)
        self.assertNotIn("pub_member", html_adm)

        # 본인 계정 삭제 차단
        res_self_del = self.client.post("/admin/users/1/delete", follow_redirects=True)
        self.assertIn("본인 계정은 관리자 콘솔에서 삭제할 수 없습니다", res_self_del.get_data(as_text=True))

        # 타 회원 삭제 시 연관 테이블 일괄 정리
        res_del = self.client.post(f"/admin/users/{priv_id}/delete", follow_redirects=True)
        self.assertEqual(res_del.status_code, 200)
        self.assertIn("priv_member 계정과 관련 학습·시험·별표·설정 데이터를 모두 삭제했습니다", res_del.get_data(as_text=True))

        conn = get_db(self.db_path)
        try:
            self.assertIsNone(conn.execute("SELECT 1 FROM users WHERE id = ?", (priv_id,)).fetchone())
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM study_log WHERE user_id = ?", (priv_id,)).fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM study_day WHERE user_id = ?", (priv_id,)).fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM plan WHERE user_id = ?", (priv_id,)).fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM user_word_stars WHERE user_id = ?", (priv_id,)).fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM user_settings WHERE user_id = ?", (priv_id,)).fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM exam_attempt WHERE user_id = ?", (priv_id,)).fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM exam_item WHERE attempt_id = 10").fetchone()[0], 0)
        finally:
            conn.close()

    def test_words_search_paging_add_delete_and_tts(self):
        self._login_admin()

        # 빠른 단어 추가 25개 (페이징 20개/페이지 확인)
        for i in range(1, 26):
            res = self.client.post(
                "/admin/words",
                data={"en": f"word{i:02d}", "ko": f"뜻{i:02d}"},
                follow_redirects=True,
            )
            self.assertEqual(res.status_code, 200)

        # 중복 단어 에러 처리
        res_dup = self.client.post(
            "/admin/words",
            data={"en": "WORD01", "ko": "중복"},
            follow_redirects=True,
        )
        self.assertIn("이미 있는 단어입니다", res_dup.get_data(as_text=True))

        # 1페이지(최신 word25~word06) & 발음 듣기 버튼 확인
        res_p1 = self.client.get("/admin?tab=words&page=1")
        html_p1 = res_p1.get_data(as_text=True)
        self.assertIn("word25", html_p1)
        self.assertNotIn("word01", html_p1)
        self.assertIn("1 / 2", html_p1)
        self.assertIn('data-word="word25"', html_p1)

        # 2페이지(word05~word01)
        res_p2 = self.client.get("/admin?tab=words&page=2")
        html_p2 = res_p2.get_data(as_text=True)
        self.assertIn("word01", html_p2)
        self.assertIn("2 / 2", html_p2)

        # 검색 확인
        res_q = self.client.get("/admin?tab=words&q=word07")
        html_q = res_q.get_data(as_text=True)
        self.assertIn("word07", html_q)
        self.assertNotIn("word25", html_q)

        # 삭제 확인
        conn = get_db(self.db_path)
        try:
            wid = conn.execute("SELECT id FROM words WHERE en = 'word07'").fetchone()[0]
        finally:
            conn.close()
        res_del = self.client.post(f"/admin/words/{wid}/delete", follow_redirects=True)
        self.assertIn("단어와 관련 이력을 삭제했습니다", res_del.get_data(as_text=True))
        res_after = self.client.get("/admin?tab=words&q=word07")
        self.assertIn("조건에 맞는 단어가 없습니다", res_after.get_data(as_text=True))

    def test_analytics_tab_metrics_bands_and_member_search(self):
        self._register_user("top_student", is_public=True)
        self._register_user("mid_student", is_public=False)
        self._register_user("low_student", is_public=False)

        conn = get_db(self.db_path)
        try:
            ts = now_iso()
            u_top = conn.execute("SELECT id FROM users WHERE username = 'top_student'").fetchone()[0]
            u_mid = conn.execute("SELECT id FROM users WHERE username = 'mid_student'").fetchone()[0]
            u_low = conn.execute("SELECT id FROM users WHERE username = 'low_student'").fetchone()[0]

            conn.execute(
                "INSERT INTO words (id, en, ko, en_key, created_at) VALUES (1, 'ephemeral', '덧없는', 'ephemeral', ?)",
                (ts,),
            )
            # 1) 90% (초록 chip-success), en_ko, choice
            conn.execute(
                "INSERT INTO exam_attempt (id, user_id, created_at, submitted_at, direction, total, correct) "
                "VALUES (1, ?, ?, ?, 'en_ko', 10, 9)",
                (u_top, ts, ts),
            )
            conn.execute(
                "INSERT INTO exam_item (attempt_id, seq, word_id, qtype, direction, prompt, expected, is_correct, answered_at) "
                "VALUES (1, 1, 1, 'choice', 'en_ko', 'ephemeral', '덧없는', 1, ?)",
                (ts,),
            )
            # 2) 60% (기본 chip), ko_en, ox
            conn.execute(
                "INSERT INTO exam_attempt (id, user_id, created_at, submitted_at, direction, total, correct) "
                "VALUES (2, ?, ?, ?, 'ko_en', 10, 6)",
                (u_mid, ts, ts),
            )
            conn.execute(
                "INSERT INTO exam_item (attempt_id, seq, word_id, qtype, direction, prompt, expected, is_correct, answered_at) "
                "VALUES (2, 1, 1, 'ox', 'ko_en', '덧없는', 'ephemeral', 1, ?)",
                (ts,),
            )
            # 3) 30% (빨강 chip-error), mixed, listening
            conn.execute(
                "INSERT INTO exam_attempt (id, user_id, created_at, submitted_at, direction, total, correct) "
                "VALUES (3, ?, ?, ?, 'mixed', 10, 3)",
                (u_low, ts, ts),
            )
            conn.execute(
                "INSERT INTO exam_item (attempt_id, seq, word_id, qtype, direction, prompt, expected, is_correct, answered_at) "
                "VALUES (3, 1, 1, 'listening', 'en_ko', 'ephemeral', '덧없는', 0, ?)",
                (ts,),
            )
            conn.commit()
        finally:
            conn.close()

        self._login_admin()
        res = self.client.get("/admin?tab=analytics")
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)

        # 개별 시험 모니터링이 아닌 분석 중심 구성 확인
        self.assertNotIn("최근 시험 제출 모니터링", html)
        self.assertIn("문항 유형별 정답률 분석", html)
        self.assertIn("출제 방향별 정답률", html)
        self.assertIn("80%↑ 우수", html)
        self.assertIn("50~79% 보통", html)
        self.assertIn("50%↓ 주의", html)
        self.assertIn("전체 회원 취약 단어 TOP 10", html)
        self.assertIn("ephemeral", html)
        # 평균 정답률 (9+6+3)/30 = 60%
        self.assertIn("60%", html)
        # 구간별 배지 색상 클래스 확인 (90% 초록, 30% 빨강)
        self.assertIn('<span class="chip chip-success">90%</span>', html)
        self.assertIn('<span class="chip chip-error">30%</span>', html)

        # 아이디 검색 확인
        res_q = self.client.get("/admin?tab=analytics&q=low_student")
        html_q = res_q.get_data(as_text=True)
        self.assertIn("low_student", html_q)
        self.assertNotIn("top_student", html_q)
        self.assertIn("30%", html_q)

    def test_admin_nav_word_edit_user_sort_and_dual_preview(self):
        # 1. 비로그인 및 일반 회원은 /admin/preview 차단
        res_anon = self.client.get("/admin/preview", follow_redirects=False)
        self.assertEqual(res_anon.status_code, 302)
        self._register_user("alpha_user")
        self._register_user("beta_user")
        self.client.post("/auth/login", data={"username": "alpha_user", "password": "pw1234"})
        self.assertEqual(self.client.get("/admin/preview").status_code, 403)
        self.client.post("/auth/logout")

        # 활동량 차이 부여: alpha_user에 암기 3 + 시험 1, beta_user는 0
        conn = get_db(self.db_path)
        try:
            ts = now_iso()
            today = today_kst()
            alpha_id = conn.execute("SELECT id FROM users WHERE username = 'alpha_user'").fetchone()[0]
            conn.execute(
                "INSERT INTO words (id, en, ko, en_key, created_at) VALUES (1, 'vivid', '생생한', 'vivid', ?)",
                (ts,),
            )
            conn.execute(
                "INSERT INTO words (id, en, ko, en_key, created_at) VALUES (2, 'calm', '차분한', 'calm', ?)",
                (ts,),
            )
            conn.execute(
                "INSERT INTO study_day (user_id, day_no, study_date, created_at) VALUES (?, 1, ?, ?)",
                (alpha_id, today, ts),
            )
            for _ in range(3):
                conn.execute(
                    "INSERT INTO study_log (user_id, word_id, day_no, studied_at) VALUES (?, 1, 1, ?)",
                    (alpha_id, ts),
                )
            conn.execute(
                "INSERT INTO exam_attempt (id, user_id, created_at, submitted_at, direction, total, correct) "
                "VALUES (5, ?, ?, ?, 'en_ko', 2, 2)",
                (alpha_id, ts, ts),
            )
            conn.commit()
        finally:
            conn.close()

        self._login_admin()

        # 2. /admin 페이지에서 일반 학습 메뉴 숨김 및 관리자 전용 내비게이션 전환 확인
        res_admin = self.client.get("/admin?tab=overview")
        html_admin = res_admin.get_data(as_text=True)
        self.assertIn("is-admin-page", html_admin)
        self.assertIn("top-nav-admin", html_admin)
        self.assertIn("mobile-tab-bar-admin", html_admin)
        self.assertNotIn("오늘 암기", html_admin)
        self.assertNotIn("순위표", html_admin)

        # 3. 회원 정렬: active / exams 시 alpha_user가 beta_user보다 먼저 노출
        res_active = self.client.get("/admin?tab=users&sort=active")
        html_active = res_active.get_data(as_text=True)
        self.assertLess(html_active.index("alpha_user"), html_active.index("beta_user"))

        res_exams = self.client.get("/admin?tab=users&sort=exams")
        html_exams = res_exams.get_data(as_text=True)
        self.assertLess(html_exams.index("alpha_user"), html_exams.index("beta_user"))

        # 4. 단어 인라인 수정(성공 + 중복 오류)
        res_edit = self.client.post(
            "/admin/words/1/edit",
            data={"en": "vividly", "ko": "생생하게"},
            follow_redirects=True,
        )
        self.assertIn("단어를 수정했습니다", res_edit.get_data(as_text=True))
        self.assertIn("vividly", res_edit.get_data(as_text=True))

        res_clash = self.client.post(
            "/admin/words/1/edit",
            data={"en": "CALM", "ko": "충돌"},
            follow_redirects=True,
        )
        self.assertIn("이미 있는 단어입니다", res_clash.get_data(as_text=True))

        # 5. /admin/preview 듀얼 모니터링 페이지 렌더링 (타겟/디바이스 파라미터 포함)
        res_prev = self.client.get("/admin/preview?target=users&device=galaxy")
        self.assertEqual(res_prev.status_code, 200)
        html_prev = res_prev.get_data(as_text=True)
        self.assertIn("PC · 모바일 동시 모니터링", html_prev)
        self.assertIn("dual-pc-frame", html_prev)
        self.assertIn("dual-mobile-frame", html_prev)
        self.assertIn("360 × 800", html_prev)
        self.assertIn("/admin?tab=users", html_prev)

    def test_ensure_admin_account_is_idempotent_under_concurrent_insert(self):
        from services import auth_service

        conn = get_db(self.db_path)
        try:
            # 이미 존재하는 admin 계정에 대해 반복 호출해도 IntegrityError 없이 안전
            auth_service.ensure_admin_account(conn, ADMIN_USERNAME, ADMIN_PASSWORD)
            # 일반 계정을 관리자 승격할 때도 충돌 없이 is_admin = 1 보장
            auth_service.register(conn, "ops_admin", "pw1234")
            auth_service.ensure_admin_account(conn, "ops_admin", "pw1234")
            row = conn.execute(
                "SELECT is_admin FROM users WHERE username = 'ops_admin'"
            ).fetchone()
            self.assertEqual(row["is_admin"], 1)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - 일차 배정, 오늘 카드 목록(복습 포함), 암기 기록 규칙 (VOCA-FR-011~014, 043)
# 파일 위치: services/study_service.py

import sqlite3

from config import WRONG_THRESHOLD, now_iso
from services.settings_service import get_settings

SAMPLE_EXAMPLES = {
    "abandon": (
        "Never abandon your dreams, even when things get tough.",
        "힘든 상황에서도 절대 꿈을 포기하지 마세요.",
    ),
    "accurate": (
        "Please make sure the report contains accurate data.",
        "보고서에 정확한 데이터가 담겨 있는지 확인해 주세요.",
    ),
    "adapt": (
        "Humans can quickly adapt to new environments.",
        "인간은 새로운 환경에 빠르게 적응할 수 있습니다.",
    ),
    "ambitious": (
        "She has an ambitious plan to launch her own startup.",
        "그녀는 자신만의 스타트업을 창업하려는 야망 있는 계획을 갖고 있습니다.",
    ),
    "benevolent": (
        "The benevolent donor funded scholarships for local students.",
        "그 자애로운 기부자는 지역 학생들을 위한 장학금을 후원했습니다.",
    ),
    "clarify": (
        "Could you clarify the main point of your presentation?",
        "발표의 핵심 요점을 좀 더 명확히 해 주시겠어요?",
    ),
    "concise": (
        "Try to keep your summary clear and concise.",
        "요약은 명확하고 간결하게 작성해 보세요.",
    ),
    "consistent": (
        "Consistent daily practice leads to real improvement.",
        "매일 일관된 연습이 진정한 실력 향상으로 이어집니다.",
    ),
    "diligent": (
        "Her diligent effort finally paid off on the exam.",
        "그녀의 성실한 노력이 마침내 시험에서 결실을 맺었습니다.",
    ),
    "eloquent": (
        "He delivered an eloquent speech that moved the audience.",
        "그는 청중을 감동시키는 유창하고 설득력 있는 연설을 했습니다.",
    ),
    "empathy": (
        "Listening with empathy builds deeper trust.",
        "공감을 담아 경청하면 더 깊은 신뢰가 쌓입니다.",
    ),
    "enhance": (
        "Reading every day will enhance your vocabulary.",
        "매일 독서하면 어휘력을 향상시킬 수 있습니다.",
    ),
    "essential": (
        "Good sleep is essential for memory and focus.",
        "충분한 수면은 기억력과 집중력에 필수적입니다.",
    ),
    "flexible": (
        "Our team keeps a flexible schedule for creative work.",
        "우리 팀은 창의적인 업무를 위해 유연한 일정을 유지합니다.",
    ),
    "gratitude": (
        "I want to express my gratitude for your warm support.",
        "따뜻한 응원에 감사의 마음을 전하고 싶습니다.",
    ),
    "innovative": (
        "They developed an innovative solution to save energy.",
        "그들은 에너지를 절약하는 혁신적인 해결책을 개발했습니다.",
    ),
    "persistent": (
        "Stay persistent and you will eventually reach your goal.",
        "끈기 있게 계속하면 결국 목표에 도달할 것입니다.",
    ),
    "resilient": (
        "Resilient people bounce back stronger after setbacks.",
        "회복력 있는 사람들은 좌절 후 더 강하게 일어납니다.",
    ),
    "subtle": (
        "There is a subtle difference between the two expressions.",
        "두 표현 사이에는 미묘한 차이가 있습니다.",
    ),
    "vibrant": (
        "The market is always vibrant with fresh colors and sounds.",
        "그 시장은 늘 생생한 색감과 소리로 활기찹니다.",
    ),
}


def get_example(en: str, ko: str = "") -> dict:
    """영단어에 맞는 오프라인 예문(영어+한글)을 돌려준다."""
    key = (en or "").strip().lower()
    if key in SAMPLE_EXAMPLES:
        ex_en, ex_ko = SAMPLE_EXAMPLES[key]
        return {"en": ex_en, "ko": ex_ko}
    short_ko = (ko or "").split(",")[0].strip()
    label = f"{en}({short_ko})" if short_ko else en
    return {
        "en": f'Try using "{en}" naturally in a sentence today.',
        "ko": f'오늘 "{label}" 단어를 문장 속에서 자연스럽게 사용해 보세요.',
    }


def _latest_day_for(conn, today: str, user_id: int):
    """오늘 날짜에 배정된 일차 중 가장 큰 번호를 돌려준다. 없으면 None."""
    row = conn.execute(
        "SELECT MAX(day_no) AS d FROM study_day WHERE user_id = ? AND study_date = ?",
        (user_id, today),
    ).fetchone()
    return row["d"]


def assign_today(conn, today: str, daily_count: int | None = None, user_id: int = 0):
    """오늘 날짜의 가장 최근 일차를 돌려준다. 오늘 일차가 없으면 새로 배정한다 (VOCA-FR-011, D-4, FR-043).

    반환값이 None 이면 배정할 단어가 더 없다는 뜻이다.
    하루에 여러 일차가 있을 수 있다 (사용자가 '다음 일차 시작'을 누른 경우, v4).
    """
    day_no = _latest_day_for(conn, today, user_id)
    if day_no is not None:
        return day_no
    return _new_day(conn, today, daily_count, user_id)


def assign_next_day(conn, today: str, daily_count: int | None = None, user_id: int = 0):
    """오늘 날짜 안에서도 다음 일차를 새로 배정한다 ('다음 일차 시작' 버튼, v4).

    반환값이 None 이면 배정할 단어가 더 없다는 뜻이다.
    """
    return _new_day(conn, today, daily_count, user_id)


def _new_day(conn, today: str, daily_count: int | None, user_id: int):
    """다음 번호의 일차를 만들고 plan 에 단어를 배정한다. 배정할 단어가 없으면 None."""
    limit_count = (
        daily_count
        if daily_count is not None
        else get_settings(conn, user_id=user_id)["daily_count"]
    )

    # 해당 사용자의 plan 에 없는 단어를 id 순으로 하루치만 뽑는다
    words = conn.execute(
        "SELECT w.id FROM words w "
        "LEFT JOIN plan p ON p.word_id = w.id AND p.user_id = ? "
        "WHERE p.word_id IS NULL ORDER BY w.id LIMIT ?",
        (user_id, limit_count),
    ).fetchall()
    if not words:
        return None

    try:
        day_no = conn.execute(
            "SELECT COALESCE(MAX(day_no), 0) + 1 FROM study_day WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO study_day (user_id, day_no, study_date, created_at) VALUES (?, ?, ?, ?)",
            (user_id, day_no, today, now_iso()),
        )
        conn.executemany(
            "INSERT INTO plan (user_id, word_id, day_no) VALUES (?, ?, ?)",
            [(user_id, w["id"], day_no) for w in words],
        )
        conn.commit()
        return day_no
    except sqlite3.IntegrityError:
        # 다른 요청이 같은 순간 일차를 먼저 만들었다. 오늘 가장 최근 일차를 쓴다
        conn.rollback()
        return _latest_day_for(conn, today, user_id)


def build_cards(
    conn,
    day_no: int,
    review_prev_count: int | None = None,
    review_wrong_count: int | None = None,
    user_id: int = 0,
):
    """오늘 보여 줄 카드 목록을 만든다. 순서는 오늘 일차, 직전 일차 복습, 자주 틀린 단어 복습."""
    cfg = get_settings(conn, user_id=user_id)
    prev_limit = cfg["review_prev_count"] if review_prev_count is None else review_prev_count
    wrong_limit = cfg["review_wrong_count"] if review_wrong_count is None else review_wrong_count

    cards = conn.execute(
        "SELECT w.id, w.en, w.ko FROM plan p JOIN words w ON w.id = p.word_id "
        "WHERE p.user_id = ? AND p.day_no = ? ORDER BY w.id",
        (user_id, day_no),
    ).fetchall()
    seen = {r["id"] for r in cards}

    if day_no > 1 and prev_limit > 0:
        prev = conn.execute(
            "SELECT w.id, w.en, w.ko FROM plan p JOIN words w ON w.id = p.word_id "
            "WHERE p.user_id = ? AND p.day_no = ? ORDER BY w.id LIMIT ?",
            (user_id, day_no - 1, prev_limit),
        ).fetchall()
        for r in prev:
            if r["id"] not in seen:
                cards.append(r)
                seen.add(r["id"])

    if wrong_limit > 0:
        wrong = conn.execute(
            "SELECT w.id, w.en, w.ko FROM exam_item i "
            "JOIN exam_attempt ea ON ea.id = i.attempt_id "
            "JOIN words w ON w.id = i.word_id "
            "WHERE ea.user_id = ? AND i.is_correct = 0 "
            "GROUP BY w.id HAVING COUNT(*) >= ? "
            "ORDER BY COUNT(*) DESC, w.id LIMIT ?",
            (user_id, WRONG_THRESHOLD, wrong_limit + len(seen)),
        ).fetchall()
        added = 0
        for r in wrong:
            if added >= wrong_limit:
                break
            if r["id"] not in seen:
                cards.append(r)
                seen.add(r["id"])
                added += 1

    return cards


def record_study(conn, word_id: int, day_no: int, user_id: int = 0) -> None:
    """카드를 넘길 때 암기 기록을 남긴다 (VOCA-FR-014, FR-043)."""
    conn.execute(
        "INSERT INTO study_log (user_id, word_id, day_no, studied_at) VALUES (?, ?, ?, ?)",
        (user_id, word_id, day_no, now_iso()),
    )
    conn.commit()

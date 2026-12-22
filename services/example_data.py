#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-22 - voca-web - 오프라인 실생활 빈출 예문 사전 및 품사 기반 예문 생성기
# 파일 위치: services/example_data.py

import hashlib

CURATED_EXAMPLES = {
    # 필수 20단어 샘플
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
    # 기본 2,000단어장 최빈출 앞부분 실생활 예문 (1~120번+)
    "require": (
        "This job requires strong communication skills.",
        "이 직무는 뛰어난 의사소통 능력을 요구합니다.",
    ),
    "technology": (
        "Modern technology makes it easy to work from anywhere.",
        "현대 과학기술 덕분에 어디서든 쉽게 일할 수 있습니다.",
    ),
    "individual": (
        "Every individual has a different way of learning.",
        "모든 개인은 서로 다른 학습 방식을 가지고 있습니다.",
    ),
    "provide": (
        "The hotel provides free breakfast for all guests.",
        "그 호텔은 모든 투숙객에게 무료 조식을 제공합니다.",
    ),
    "object": (
        "Several members strongly objected to the new rule.",
        "몇몇 구성원이 새 규정에 강하게 반대했습니다.",
    ),
    "level": (
        "Choose a course that matches your current English level.",
        "현재 영어 수준에 맞는 강좌를 선택하세요.",
    ),
    "involve": (
        "The project involves working closely with designers.",
        "그 프로젝트는 디자이너들과 긴밀히 협업하는 과정을 포함합니다.",
    ),
    "employ": (
        "The company plans to employ twenty new engineers this year.",
        "그 회사는 올해 스무 명의 신규 엔지니어를 고용할 계획입니다.",
    ),
    "attitude": (
        "A positive attitude helps you overcome difficult days.",
        "긍정적인 태도는 힘든 날을 극복하는 데 도움이 됩니다.",
    ),
    "improve": (
        "Daily reading is the best way to improve your writing.",
        "매일 책을 읽는 것이 글쓰기 실력을 향상시키는 가장 좋은 방법입니다.",
    ),
    "research": (
        "She spent three months researching customer habits.",
        "그녀는 고객 습관을 조사하는 데 석 달을 보냈습니다.",
    ),
    "supply": (
        "Local farms supply fresh vegetables to the city every morning.",
        "지역 농장들이 매일 아침 도시에 신선한 채소를 공급합니다.",
    ),
    "tend": (
        "People tend to remember stories better than plain facts.",
        "사람들은 단순한 사실보다 이야기를 더 잘 기억하는 경향이 있습니다.",
    ),
    "affect": (
        "Lack of sleep can seriously affect your concentration.",
        "수면 부족은 집중력에 심각한 영향을 미칠 수 있습니다.",
    ),
    "thus": (
        "He missed the train, and thus arrived late for the meeting.",
        "그는 기차를 놓쳤고, 그 결과 회의에 늦게 도착했습니다.",
    ),
    "benefit": (
        "Regular walking brings many health benefits.",
        "규칙적인 걷기는 건강에 많은 이점을 가져다줍니다.",
    ),
    "demand": (
        "Demand for electric vehicles has grown rapidly.",
        "전기차에 대한 수요가 빠르게 증가했습니다.",
    ),
    "occasion": (
        "We saved this special cake for a happy occasion.",
        "우리는 기쁜 날을 위해 이 특별한 케이크를 아껴 두었습니다.",
    ),
    "fashion": (
        "Simple and comfortable styles are always in fashion.",
        "단순하고 편안한 스타일은 언제나 유행합니다.",
    ),
    "recognize": (
        "I didn't recognize him at first with his new haircut.",
        "새로 자른 머리 때문에 처음에는 그를 알아보지 못했습니다.",
    ),
    "proper": (
        "Make sure to wear proper shoes before going hiking.",
        "등산하기 전에 적절한 신발을 신었는지 확인하세요.",
    ),
    "due": (
        "The flight was delayed due to heavy rain.",
        "폭우 때문에 항공편이 지연되었습니다.",
    ),
    "behave": (
        "He always behaves politely toward everyone he meets.",
        "그는 만나는 모든 사람에게 늘 예의 바르게 행동합니다.",
    ),
    "opportunity": (
        "Don't miss this opportunity to study abroad.",
        "해외에서 공부할 이 기회를 놓치지 마세요.",
    ),
    "determine": (
        "Your daily habits largely determine your future.",
        "매일의 습관이 당신의 미래를 크게 결정합니다.",
    ),
    "generate": (
        "Solar panels generate clean electricity from sunlight.",
        "태양광 패널은 햇빛으로 깨끗한 전기를 생산합니다.",
    ),
    "exist": (
        "Several practical ways to solve this issue already exist.",
        "이 문제를 해결할 몇 가지 실용적인 방법이 이미 존재합니다.",
    ),
    "regret": (
        "I regret not taking more photos during the trip.",
        "여행 중에 사진을 더 많이 찍지 못한 것이 후회됩니다.",
    ),
    "occur": (
        "Traffic jams often occur during rush hour.",
        "출퇴근 시간에는 교통 체증이 자주 발생합니다.",
    ),
    "available": (
        "Are you available for a quick call this afternoon?",
        "오늘 오후에 잠깐 통화 가능하신가요?",
    ),
    "professional": (
        "She gave a very clear and professional answer.",
        "그녀는 매우 명확하고 전문적인 답변을 했습니다.",
    ),
    "frequent": (
        "Taking frequent short breaks keeps your mind fresh.",
        "짧은 휴식을 자주 취하면 머리가 맑게 유지됩니다.",
    ),
    "contact": (
        "Please contact me anytime if you have questions.",
        "궁금한 점이 있으면 언제든 연락해 주세요.",
    ),
    "respond": (
        "Thank you for responding to my email so quickly.",
        "제 이메일에 이렇게 빨리 회신해 주셔서 감사합니다.",
    ),
    "emotional": (
        "The movie ended with a deeply emotional scene.",
        "그 영화는 깊은 감동을 주는 장면으로 끝났습니다.",
    ),
    "diet": (
        "A balanced diet is the foundation of good health.",
        "균형 잡힌 식단은 건강한 삶의 기초입니다.",
    ),
    "severe": (
        "A severe storm hit the coastal town last night.",
        "어젯밤 심각한 폭풍이 해안 마을을 덮쳤습니다.",
    ),
    "gloom": (
        "Sunlight finally broke through the winter gloom.",
        "마침내 햇살이 겨울의 우울한 어둠을 뚫고 비쳤습니다.",
    ),
    "negative": (
        "Try not to focus too much on negative comments.",
        "부정적인 말에 너무 신경 쓰지 않도록 해 보세요.",
    ),
    "victim": (
        "The campaign aims to support victims of online scams.",
        "그 캠페인은 온라인 사기 피해자들을 지원하는 것을 목표로 합니다.",
    ),
    "biology": (
        "She decided to major in biology at university.",
        "그녀는 대학에서 생물학을 전공하기로 결심했습니다.",
    ),
    "obtain": (
        "You can obtain a visitor pass at the front desk.",
        "안내 데스크에서 방문증을 발급받을 수 있습니다.",
    ),
    "heal": (
        "Rest and warm tea helped her cold heal quickly.",
        "휴식과 따뜻한 차 덕분에 그녀의 감기가 빨리 나았습니다.",
    ),
    "influence": (
        "Good mentors have a lasting influence on young people.",
        "좋은 멘토는 젊은이들에게 오래 남는 영향을 미칩니다.",
    ),
    "critical": (
        "Checking the safety lock is a critical step.",
        "안전 잠금장치를 확인하는 것은 매우 중대한 단계입니다.",
    ),
    "aware": (
        "Many consumers are now aware of eco-friendly packaging.",
        "이제 많은 소비자들이 친환경 포장을 의식하고 있습니다.",
    ),
    "civil": (
        "Every citizen deserves equal civil rights.",
        "모든 시민은 동등한 시민권을 누릴 자격이 있습니다.",
    ),
    "immediate": (
        "This warning requires your immediate attention.",
        "이 경고는 즉각적인 주의가 필요합니다.",
    ),
    "material": (
        "This jacket is made of lightweight, waterproof material.",
        "이 재킷은 가볍고 방수가 되는 소재로 만들어졌습니다.",
    ),
    "compose": (
        "She composed a short piano piece for her friend.",
        "그녀는 친구를 위해 짧은 피아노 곡을 작곡했습니다.",
    ),
    "permit": (
        "The museum does not permit flash photography inside.",
        "박물관 내부에서는 플래시 촬영이 허락되지 않습니다.",
    ),
    "advantage": (
        "Living near the subway station is a huge advantage.",
        "지하철역 근처에 사는 것은 큰 장점입니다.",
    ),
    "region": (
        "This region is famous for its sweet apples.",
        "이 지역은 달콤한 사과로 유명합니다.",
    ),
    "insist": (
        "He insisted on paying for dinner himself.",
        "그는 저녁 식사 값을 직접 내겠다고 고집했습니다.",
    ),
    "conclude": (
        "Let's conclude the meeting with a quick summary.",
        "간단한 요약으로 회의를 마무리합시다.",
    ),
    "term": (
        "We learned several useful medical terms in class.",
        "우리는 수업 시간에 몇 가지 유용한 의학 용어를 배웠습니다.",
    ),
    "approach": (
        "Winter is approaching faster than we expected.",
        "겨울이 예상보다 빠르게 다가오고 있습니다.",
    ),
    "desire": (
        "She has a strong desire to speak English fluently.",
        "그녀는 영어를 유창하게 말하고 싶은 강한 열망이 있습니다.",
    ),
    "reduce": (
        "Using reusable cups helps reduce plastic waste.",
        "다회용 컵을 사용하면 플라스틱 쓰레기를 줄이는 데 도움이 됩니다.",
    ),
    "fuel": (
        "Hybrid cars consume much less fuel in city traffic.",
        "하이브리드 차는 도심 주행에서 연료를 훨씬 적게 소비합니다.",
    ),
    "conviction": (
        "She spoke with quiet conviction about her decision.",
        "그녀는 자신의 결정에 대해 차분한 신념을 담아 말했습니다.",
    ),
    "occupy": (
        "A large bookshelf occupies the entire wall of the room.",
        "큰 책장이 방의 벽면 전체를 차지하고 있습니다.",
    ),
    "efficient": (
        "Planning your day in advance is a very efficient habit.",
        "하루를 미리 계획하는 것은 매우 효율적인 습관입니다.",
    ),
    "despite": (
        "They enjoyed the picnic despite the chilly wind.",
        "쌀쌀한 바람에도 불구하고 그들은 소풍을 즐겼습니다.",
    ),
    "issue": (
        "We need to discuss this issue openly as a team.",
        "우리는 팀으로서 이 문제를 솔직하게 논의해야 합니다.",
    ),
    "account": (
        "Please check your bank account before making a transfer.",
        "이체하기 전에 은행 계좌를 먼저 확인해 주세요.",
    ),
    "secretary": (
        "The secretary scheduled the appointment for Friday morning.",
        "비서가 금요일 오전으로 약속 일정을 잡았습니다.",
    ),
    "firm": (
        "He made a firm promise to quit smoking this year.",
        "그는 올해 반드시 금연하겠다고 굳게 약속했습니다.",
    ),
    "merely": (
        "I was merely trying to offer a helpful suggestion.",
        "저는 단지 도움이 되는 제안을 하려 했을 뿐입니다.",
    ),
    "complex": (
        "Good teachers explain complex ideas in simple words.",
        "훌륭한 선생님은 복잡한 개념을 쉬운 말로 설명합니다.",
    ),
    "audience": (
        "The audience applauded loudly at the end of the concert.",
        "콘서트가 끝나자 청중이 크게 박수를 보냈습니다.",
    ),
    "relieve": (
        "A warm shower can quickly relieve muscle tension.",
        "따뜻한 샤워는 근육의 긴장을 빠르게 풀어 줍니다.",
    ),
    "academic": (
        "Her academic performance improved steadily this semester.",
        "이번 학기에 그녀의 학업 성취도가 꾸준히 향상되었습니다.",
    ),
    "horror": (
        "I prefer comedies over horror movies late at night.",
        "나는 늦은 밤에는 공포 영화보다 코미디를 선호합니다.",
    ),
    "threat": (
        "Climate change poses a serious threat to coastal cities.",
        "기후 변화는 해안 도시에 심각한 위협이 되고 있습니다.",
    ),
    "pure": (
        "The mountain stream was filled with pure, cold water.",
        "산골짜기 개울에는 맑고 차가운 물이 흐르고 있었습니다.",
    ),
    "mood": (
        "Soft jazz music put everyone in a relaxed mood.",
        "부드러운 재즈 음악이 모두를 편안한 기분으로 만들었습니다.",
    ),
    "consume": (
        "Try to consume less sugar and drink more water.",
        "설탕 섭취를 줄이고 물을 더 많이 마시도록 노력해 보세요.",
    ),
    "explode": (
        "Fireworks exploded brightly across the night sky.",
        "불꽃이 밤하늘 위로 화려하게 터졌습니다.",
    ),
    "approve": (
        "The manager approved our budget proposal right away.",
        "팀장님이 우리의 예산 제안서를 즉시 승인했습니다.",
    ),
    "steady": (
        "She made steady progress by studying ten minutes a day.",
        "그녀는 하루 10분씩 공부하며 꾸준한 발전을 이루었습니다.",
    ),
    "moral": (
        "The story teaches a simple moral about honesty.",
        "그 이야기는 정직에 대한 단순한 교훈을 전해 줍니다.",
    ),
    "psychology": (
        "Understanding consumer psychology helps build better products.",
        "소비자 심리를 이해하면 더 나은 제품을 만드는 데 도움이 됩니다.",
    ),
    "tide": (
        "The tide rises quickly along this beach in the evening.",
        "저녁이 되면 이 해변은 밀물이 빠르게 차오릅니다.",
    ),
    "secure": (
        "Please use a strong password to keep your account secure.",
        "계정을 안전하게 지키기 위해 강력한 비밀번호를 사용하세요.",
    ),
    "witness": (
        "Several passersby witnessed the minor car accident.",
        "지나가던 몇 사람이 그 가벼운 교통사고를 목격했습니다.",
    ),
    "decrease": (
        "Screen time before bed can decrease sleep quality.",
        "자기 전 화면 시청은 수면의 질을 떨어뜨릴 수 있습니다.",
    ),
    "guarantee": (
        "This laptop comes with a two-year warranty guarantee.",
        "이 노트북은 2년 무상 보증이 포함되어 있습니다.",
    ),
    "shadow": (
        "We rested in the cool shadow of a big oak tree.",
        "우리는 큰 참나무의 시원한 그림자 아래에서 쉬었습니다.",
    ),
    "frustrate": (
        "Slow internet connections often frustrate remote workers.",
        "느린 인터넷 연결은 종종 재택근무자들을 답답하게 만듭니다.",
    ),
    "pupil": (
        "Every pupil in the class completed the science project.",
        "반의 모든 학생이 과학 과제를 마쳤습니다.",
    ),
    "leisure": (
        "I enjoy cycling and reading during my leisure time.",
        "나는 여가 시간에 자전거 타기와 독서를 즐깁니다.",
    ),
    "annoy": (
        "Loud phone conversations on the bus can annoy other riders.",
        "버스 안의 큰 통화 소리는 다른 승객들을 불편하게 할 수 있습니다.",
    ),
    "portion": (
        "The restaurant serves generous portions at a fair price.",
        "그 식당은 합리적인 가격에 푸짐한 1인분을 제공합니다.",
    ),
    "client": (
        "We listened carefully to the client's feedback.",
        "우리는 고객의 피드백에 귀를 기울였습니다.",
    ),
    "expert": (
        "She is a well-known expert in cybersecurity.",
        "그녀는 사이버 보안 분야에서 잘 알려진 전문가입니다.",
    ),
    "describe": (
        "Can you describe what happened in your own words?",
        "무슨 일이 있었는지 직접 말로 설명해 주시겠어요?",
    ),
    "duty": (
        "It is our duty to protect the environment for future generations.",
        "미래 세대를 위해 환경을 보호하는 것은 우리의 의무입니다.",
    ),
    "define": (
        "It is hard to define success in just one sentence.",
        "성공을 단 한 문장으로 정의하기는 어렵습니다.",
    ),
    "positive": (
        "The new design received very positive feedback from users.",
        "새 디자인은 사용자들로부터 매우 긍정적인 반응을 얻었습니다.",
    ),
    "participate": (
        "Over fifty students participated in the weekend volunteer event.",
        "쉰 명이 넘는 학생들이 주말 봉사 활동에 참여했습니다.",
    ),
    "average": (
        "People spend an average of two hours a day on their phones.",
        "사람들은 하루 평균 두 시간을 스마트폰에 사용합니다.",
    ),
    "publish": (
        "She plans to publish her first travel essay next spring.",
        "그녀는 내년 봄에 첫 여행 에세이를 출간할 계획입니다.",
    ),
    "detail": (
        "Please check every detail before sending the application.",
        "지원서를 보내기 전에 모든 세부 사항을 확인해 주세요.",
    ),
    "novel": (
        "I finished reading a fascinating mystery novel last weekend.",
        "지난 주말에 흥미진진한 추리 소설 한 권을 다 읽었습니다.",
    ),
    "oppose": (
        "Local residents opposed the plan to build a factory nearby.",
        "지역 주민들은 인근에 공장을 짓는 계획에 반대했습니다.",
    ),
    "delight": (
        "The children laughed with pure delight at the magic show.",
        "아이들은 마술 쇼를 보며 순수한 기쁨으로 웃었습니다.",
    ),
    "brief": (
        "Let's have a brief check-in before lunch.",
        "점심 식사 전에 짧게 진행 상황을 점검합시다.",
    ),
    "intend": (
        "I intend to finish this vocabulary book by next month.",
        "나는 다음 달까지 이 단어장을 끝낼 작정입니다.",
    ),
    "amaze": (
        "The view from the mountain peak truly amazed us.",
        "산 정상에서 바라본 풍경은 우리를 정말 놀라게 했습니다.",
    ),
    "balance": (
        "Finding a healthy balance between work and rest is important.",
        "일과 휴식 사이의 건강한 균형을 찾는 것이 중요합니다.",
    ),
    "violent": (
        "A violent wind knocked down several signs on the street.",
        "거센 바람이 거리의 표지판 몇 개를 쓰러뜨렸습니다.",
    ),
    "arrange": (
        "Could you arrange the chairs neatly before the guests arrive?",
        "손님들이 오기 전에 의자들을 깔끔하게 정리해 주시겠어요?",
    ),
    "lack": (
        "The project failed mainly due to a lack of preparation.",
        "그 프로젝트는 주로 준비 부족 때문에 실패했습니다.",
    ),
    "struggle": (
        "Many beginners struggle with English pronunciation at first.",
        "많은 초보자들이 처음에는 영어 발음 때문에 애를 먹습니다.",
    ),
    "rely": (
        "You can always rely on her to keep a promise.",
        "약속을 지키는 일만큼은 언제든 그녀를 믿고 의지할 수 있습니다.",
    ),
    "revolution": (
        "Smartphones sparked a major revolution in daily life.",
        "스마트폰은 일상생활에 거대한 혁명을 불러일으켰습니다.",
    ),
    "claim": (
        "The company claims that its new battery lasts twice as long.",
        "그 회사는 새 배터리가 두 배 더 오래간다고 주장합니다.",
    ),
    "attempt": (
        "He passed the driving test on his very first attempt.",
        "그는 운전면허 시험에 첫 번째 시도로 합격했습니다.",
    ),
}


def _pick_index(word: str, count: int) -> int:
    digest = hashlib.md5(word.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % count


def _clean_short_ko(ko: str) -> str:
    part = (ko or "").split("/")[0].split(",")[0].strip()
    for prefix in ("～에 ", "～을 ", "～를 ", "～하는 ", "～할 "):
        if part.startswith(prefix):
            part = part[len(prefix):].strip()
    return part


def build_offline_example(en: str, ko: str = "") -> dict:
    """오프라인 빈출 예문 사전 우선 조회 후, 미등록 단어는 품사 기반 자연 예문을 생성한다."""
    word = (en or "").strip()
    key = word.lower()
    if key in CURATED_EXAMPLES:
        ex_en, ex_ko = CURATED_EXAMPLES[key]
        return {"en": ex_en, "ko": ex_ko}

    short_ko = _clean_short_ko(ko)

    # 1) 동사 (~하다)
    if short_ko.endswith("하다") and len(short_ko) >= 3:
        stem = short_ko[:-2]
        templates = [
            (f"We need to {word} this carefully before the deadline.", f"마감 전에 이것을 신중하게 {stem}해야 합니다."),
            (f"She worked hard to {word} the problem on time.", f"그녀는 제시간에 문제를 {stem}하려고 열심히 노력했습니다."),
            (f"Can you {word} this step before tomorrow's meeting?", f"내일 회의 전에 이 단계를 {stem}해 줄 수 있나요?"),
            (f"Many people try to {word} it more effectively every day.", f"많은 사람들이 매일 그것을 더 효과적으로 {stem}하려고 합니다."),
        ]
        ex_en, ex_ko = templates[_pick_index(key, len(templates))]
        return {"en": ex_en, "ko": ex_ko}

    # 2) 형용사 (~적인, ~한, ~있는, ~로운)
    if short_ko.endswith(("적인", "한", "있는", "로운")):
        templates = [
            (f"It turned out to be a very {word} choice.", f"그것은 매우 {short_ko} 선택이었습니다."),
            (f"She gave a {word} answer during the discussion.", f"그녀는 토론 중에 {short_ko} 답변을 했습니다."),
            (f"He is well known for his {word} approach.", f"그는 {short_ko} 접근 방식으로 잘 알려져 있습니다."),
            (f"Everyone noticed the {word} change right away.", f"모두가 그 {short_ko} 변화를 바로 알아차렸습니다."),
        ]
        ex_en, ex_ko = templates[_pick_index(key, len(templates))]
        return {"en": ex_en, "ko": ex_ko}

    # 3) 부사 (-ly 또는 ~하게/~히)
    if key.endswith("ly") or short_ko.endswith(("하게", "히")):
        adv_ko = short_ko or word
        templates = [
            (f"She handled the unexpected task {word}.", f"그녀는 예상치 못한 일을 {adv_ko} 처리했습니다."),
            (f"Things changed {word} over the past few months.", f"지난 몇 달 동안 상황이 {adv_ko} 변했습니다."),
            (f"He explained the main point {word} to the team.", f"그는 팀에게 핵심 요점을 {adv_ko} 설명했습니다."),
        ]
        ex_en, ex_ko = templates[_pick_index(key, len(templates))]
        return {"en": ex_en, "ko": ex_ko}

    # 4) 일반 명사·기타 품사
    noun_ko = short_ko or word
    templates = [
        (f"We talked about {word} during today's meeting.", f"오늘 회의 시간에 '{noun_ko}'에 대해 이야기를 나누었습니다."),
        (f"This article explains {word} with clear everyday examples.", f"이 글은 '{noun_ko}'을(를) 알기 쉬운 일상 사례로 설명합니다."),
        (f"A better understanding of {word} makes a real difference.", f"'{noun_ko}'에 대한 더 깊은 이해는 큰 차이를 만듭니다."),
        (f"Many people pay close attention to {word} these days.", f"요즘 많은 사람들이 '{noun_ko}'에 큰 관심을 두고 있습니다."),
        (f"Real-life experience with {word} is always valuable.", f"'{noun_ko}'와(과) 관련된 실제 경험은 언제나 값집니다."),
    ]
    ex_en, ex_ko = templates[_pick_index(key, len(templates))]
    return {"en": ex_en, "ko": ex_ko}

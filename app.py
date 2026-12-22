#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-25 - voca-web - Flask 앱 생성(create_app), DB 초기화, Blueprint 등록, 첫 화면
# 파일 위치: app.py

from flask import Flask, Response, abort, render_template, request, session

from config import ADMIN_PASSWORD, ADMIN_USERNAME, DB_PATH, MAX_CONTENT_LENGTH, SECRET_KEY
from db import close_request_db, get_db, init_db
from routes.admin import bp as admin_bp
from routes.auth import bp as auth_bp
from routes.auth import current_user
from routes.exam import bp as exam_bp
from routes.ranking import bp as ranking_bp
from routes.settings import bp as settings_bp
from routes.stats import bp as stats_bp
from routes.study import bp as study_bp
from routes.words import bp as words_bp
from services import auth_service, qr_service, stats_service

# 첫 화면 아래 외부 링크와 QR 코드. key 는 /home-qr/<key> 주소에 쓰인다 (허용된 키만 QR 을 만든다)
HOME_LINKS = [
    ("ict", "ICT폴리텍대학 바로가기", "https://www.ict.ac.kr/home/main"),
    ("scholarship", "국가장학금 신청", "https://www.ict.ac.kr/board/detail/notice/1763"),
]
HOME_LINK_MAP = {key: (label, url) for key, label, url in HOME_LINKS}


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.update(SECRET_KEY=SECRET_KEY, MAX_CONTENT_LENGTH=MAX_CONTENT_LENGTH)

    # 처음 실행하면 테이블을 자동으로 만든다 (VOCA-NFR-003)
    init_db(DB_PATH)
    conn = get_db(DB_PATH)
    try:
        auth_service.ensure_admin_account(conn, ADMIN_USERNAME, ADMIN_PASSWORD)
    finally:
        conn.close()
    app.teardown_appcontext(close_request_db)

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(words_bp, url_prefix="/words")
    app.register_blueprint(study_bp, url_prefix="/study")
    app.register_blueprint(exam_bp, url_prefix="/exam")
    app.register_blueprint(stats_bp, url_prefix="/stats")
    app.register_blueprint(ranking_bp, url_prefix="/ranking")
    app.register_blueprint(settings_bp, url_prefix="/settings")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.context_processor
    def inject_user():
        return {"current_user": current_user()}

    @app.get("/")
    def index():
        # 첫 화면. 링크·주소는 "/" 기준 상대 경로로 쓴다 (VOCA-SUB-033)
        from routes.study import build_study_state
        from services import ranking_service, settings_service

        user = current_user()
        conn = get_db()
        dashboard = None
        home_study = None
        home_exam = None
        if user:
            uid = user["id"]
            home_study = build_study_state(conn, uid, index=0)
            dashboard = stats_service.get_dashboard_summary(conn, user_id=uid)
            word_count = conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]
            cfg = settings_service.get_settings(conn, user_id=uid)
            home_exam = {"word_count": word_count, "settings": cfg}
        top_rankers = ranking_service.list_public_ranking(conn)[:3]
        return render_template(
            "index.html",
            home_links=HOME_LINKS,
            dashboard=dashboard,
            home_study=home_study,
            home_exam=home_exam,
            top_rankers=top_rankers,
            msg=request.args.get("msg", ""),
        )

    @app.get("/home-qr/<key>")
    def home_qr(key):
        # 첫 화면 외부 링크의 QR 코드 (SVG). 목록에 없는 키는 404
        if key not in HOME_LINK_MAP:
            abort(404)
        _, url = HOME_LINK_MAP[key]
        return Response(qr_service.make_svg(url), mimetype="image/svg+xml")

    return app


# gunicorn 은 "app:app" 으로 이 객체를 실행한다 (Dockerfile CMD 참고)
app = create_app()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - voca-web - 텍스트를 SVG QR 코드 바이트로 바꾸는 함수 (VOCA-FR-063)
# 파일 위치: services/qr_service.py

import io

import qrcode
from qrcode.image.svg import SvgPathImage


def make_svg(text: str) -> bytes:
    """text 를 담은 QR 코드를 SVG 바이트로 돌려준다.

    SVG 는 이미지 파일을 따로 만들지 않고 응답 본문에 바로 넣을 수 있어서 쓴다.
    """
    img = qrcode.make(text, image_factory=SvgPathImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue()

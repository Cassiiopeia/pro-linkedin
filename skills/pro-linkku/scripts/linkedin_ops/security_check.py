"""LinkedIn's security check (robot test, checkpoint): recognised in every opened page, never answered (#290)"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

BODY_TEXT_TIMEOUT_MILLISECONDS = 2000  # 화면 글 읽기 상한
PROTECTION_HOST_SUFFIXES = ("protechts.net",)
# 로봇 확인 상자 (보이는 것만): 평소 화면의 숨은 reCAPTCHA 는 size=invisible 이거나 크기 0
ROBOT_CHECK_SELECTOR = ", ".join(f"{selector}:visible" for selector in (
    "iframe[src*='/recaptcha/']:not([src*='size=invisible'])", "iframe[src*='arkoselabs']", "iframe[src*='funcaptcha']",
    "form#captcha-challenge"))
# 글자 판정은 로그인, 점검 주소에서만 (피드 글의 같은 낱말은 제외)
GATE_PATHS = ("/login", "/checkpoint", "/authwall", "/uas/", "/signup")
ROBOT_CHECK_TEXT = re.compile(r"빠른 보안 인증|로봇이 아닙니다|quick security (check|verification)|not a robot|"
                              r"verify (that )?you(\s+a|')re (a )?human", re.IGNORECASE)


def has_robot_check(page) -> bool:
    address = urlsplit(page.url)
    if (address.hostname or "").endswith(PROTECTION_HOST_SUFFIXES):
        return True
    try:
        if page.locator(ROBOT_CHECK_SELECTOR).count():
            return True
        return address.path.startswith(GATE_PATHS) and bool(ROBOT_CHECK_TEXT.search(page.inner_text("body", timeout=BODY_TEXT_TIMEOUT_MILLISECONDS)))
    except Exception:  # 이동 중이거나 닫힌 화면: 다음 확인에서 다시 판정
        return False

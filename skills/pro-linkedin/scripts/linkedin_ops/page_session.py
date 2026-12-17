"""Is the window signed in: proven by a load, never read from an old page"""
from __future__ import annotations

from urllib.parse import urlsplit


def status(page, plan: dict) -> dict:
    """Signed in or not, proven by one load; `is_logged_in` is None when nothing may be loaded"""
    # 보안 점검 화면에 머무는 창: 사람이 답하는 중. 새로 열지 않고 정지 기간도 새로 걸지 않음
    address = urlsplit(page.url)
    if ((address.hostname or "").endswith(PROTECTION_HOST_SUFFIXES) or address.path.startswith(PROTECTION_PATHS)
            or page.locator("form#captcha-challenge").count()):
        return {"ok": True, "url_path": address.path, "is_logged_in": None, "is_security_check": True}
    # 로그인 화면에 머무는 창: 사람이 입력 중일 수 있어 새로 열지 않음
    if page.url.startswith(plan["base"]) and urlsplit(page.url).path.startswith(LOGIN_PATHS):
        return session_of(page, plan)
    if not plan.get("may_load"):
        return {"ok": True, "url_path": urlsplit(page.url).path, "is_logged_in": None}
    # 새 탭에서 확인: 채워 둔 입력 창 유지
    tab = page.context.new_page()
    try:
        tab.goto(plan["base"] + "/feed/", wait_until="domcontentloaded")
        check_protection(tab)
        return session_of(tab, plan)
    finally:
        tab.close()


def session_of(page, plan: dict) -> dict:
    path = urlsplit(page.url).path
    on_site = page.url.startswith(plan["base"])
    return {"ok": True, "url_path": path, "is_on_site": on_site,
            "is_logged_in": on_site and path != "/" and not path.startswith(LOGIN_PATHS)}

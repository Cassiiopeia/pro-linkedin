"""Sign in with the method the user chose. A rejected password is never typed twice; a second step waits for a person"""
from __future__ import annotations

from urllib.parse import urlsplit

from linkedin_ops import creds, paths, store

LOGIN_PATHS = ("/login", "/authwall", "/checkpoint", "/uas/", "/signup")


def is_signed_in(page, base: str) -> bool:
    path = urlsplit(page.url).path
    return page.url.startswith(base) and path != "/" and not any(path.startswith(p) for p in LOGIN_PATHS)


def _failure_mark():
    return paths.work_dir("signin_failed")


def _stop(code: str, message: str) -> dict:
    return {"ok": False, "code": code, "is_logged_in": False, "error": message}


def _password_form(page, secret: dict) -> None:
    page.locator("input[type=email], input[name=session_key], #username").first.fill(secret["user"])
    box = page.locator("input[type=password]:visible").first
    box.fill(secret["password"])
    box.press("Enter")


def _google(page, secret: dict) -> dict | None:
    """LinkedIn's Google button lives in a frame and opens a second window"""
    frame = page.frame_locator("iframe[src*='accounts.google.com']").first
    with page.context.expect_page(timeout=20_000) as opened:
        frame.locator("[role=button]").first.click()
    popup = opened.value
    popup.bring_to_front()  # a window behind the first one stalls on its loading bar
    popup.locator("#identifierId").fill(secret["user"])
    popup.locator("#identifierNext button").click()
    box = popup.locator("input[type=password]:visible").first
    box.wait_for(timeout=30_000)
    box.fill(secret["password"])
    popup.locator("#passwordNext button").click()
    for _ in range(20):
        page.wait_for_timeout(1000)
        if popup.is_closed():
            return None
        if "/challenge/" in popup.url and "/challenge/pwd" not in popup.url:
            text = " ".join(popup.inner_text("body").split())[:300]
            return _stop("needs_phone_approval", f"Google asks for a second step; approve it, then run status: {text}")
    return _stop("signin_failed", "Google did not accept the sign-in; check the stored credential")


def run(page, base: str) -> dict:
    settings = store.settings()
    page.goto(base + "/feed/", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    if is_signed_in(page, base):
        _failure_mark().unlink(missing_ok=True)
        return {"ok": True, "is_logged_in": True, "summary": "signed in"}
    method = settings["signin_method"]
    if method == "manual":
        page.goto(base + "/login/", wait_until="domcontentloaded")
        page.bring_to_front()
        return _stop("sign_in_yourself", "sign in in the window that opened, then run status")
    if _failure_mark().exists():
        return _stop("signin_failed", "the last automatic sign-in failed; fix the credential, then `signin reset`")
    try:
        secret = creds.load(settings["credential"])
        page.goto(base + "/login/", wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        stopped = None
        if method == "google":
            stopped = _google(page, secret)
        else:
            _password_form(page, secret)
    except creds.CredentialError as error:
        return _stop("credential_missing", str(error))
    except Exception as error:  # a changed screen: say so, and do not try again by itself
        _failure_mark().parent.mkdir(parents=True, exist_ok=True)
        _failure_mark().write_text("failed", encoding="utf-8")
        return _stop("signin_screen_changed", f"the sign-in screen did not behave as expected ({type(error).__name__})")
    if stopped:
        if stopped["code"] == "signin_failed":
            _failure_mark().write_text("failed", encoding="utf-8")
        return stopped
    page.wait_for_timeout(5000)
    if is_signed_in(page, base):
        return {"ok": True, "is_logged_in": True, "summary": "signed in"}
    if urlsplit(page.url).path.startswith("/checkpoint"):
        return _stop("needs_verification", "LinkedIn asks for a second step; complete it in the window, then run status")
    _failure_mark().parent.mkdir(parents=True, exist_ok=True)
    _failure_mark().write_text("failed", encoding="utf-8")
    return _stop("signin_failed", "not signed in after submitting; check the stored credential")

"""Sign in with the method the user chose. A rejected password is never typed twice; a second step waits for a person"""
from __future__ import annotations

from urllib.parse import urlsplit

from linkedin_ops import creds, paths, signin_choice, signin_google, store

DEFAULT_WAIT_SECONDS = 180  # how long a sign-in waits for a person to approve on the phone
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


def _google(page, secret: dict, wait_seconds: int) -> dict | None:
    """LinkedIn's Google button lives in a frame and opens a second window; its screens are walked by signin_google"""
    frame = page.frame_locator("iframe[src*='accounts.google.com']").first
    with page.context.expect_page(timeout=20_000) as opened:
        frame.locator("[role=button]").first.click()
    popup = opened.value
    popup.bring_to_front()  # a window behind the first one stalls on its loading bar
    popup.locator(signin_google.IDENTIFIER_BOX).fill(secret["user"])
    popup.locator("#identifierNext button").click()
    return _stop_from(signin_google.drive(popup, secret, wait_seconds))


def _stop_from(stopped: dict | None) -> dict | None:
    return None if stopped is None else _stop(stopped["code"], stopped["error"])


def wait_for_linkedin(page, base: str, wait_seconds: int) -> dict:
    """After Google: LinkedIn itself may ask for a confirmation in its app while the address stays /login/"""
    for _ in range(max(wait_seconds, 5)):
        page.wait_for_timeout(1000)
        if is_signed_in(page, base):
            return {"ok": True, "is_logged_in": True, "summary": "signed in"}
        if urlsplit(page.url).path.startswith("/checkpoint"):
            return _stop("needs_verification", "LinkedIn asks for a second step; complete it in the window, then run status")
    if signin_google.has_linkedin_app_prompt(page):
        return _stop("needs_linkedin_app_approval",
                     "LinkedIn asks to confirm this sign-in in its phone app: open the app and approve, then run login --wait")
    _failure_mark().parent.mkdir(parents=True, exist_ok=True)
    _failure_mark().write_text("failed", encoding="utf-8")
    return _stop("signin_failed", "not signed in after submitting; check the stored credential")


def run(page, base: str, wait_seconds: int = DEFAULT_WAIT_SECONDS) -> dict:
    settings = store.settings()
    page.goto(base + "/feed/", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    if is_signed_in(page, base):
        _failure_mark().unlink(missing_ok=True)
        return {"ok": True, "is_logged_in": True, "summary": "signed in"}
    if not store.is_signin_chosen():
        return signin_choice.question()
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
            stopped = _google(page, secret, wait_seconds)
        else:
            _password_form(page, secret)
    except creds.CredentialError as error:
        return _stop("credential_missing", str(error))
    except Exception as error:  # a changed screen: say so, and do not try again by itself
        _failure_mark().parent.mkdir(parents=True, exist_ok=True)
        _failure_mark().write_text("failed", encoding="utf-8")
        return _stop("signin_screen_changed", f"the sign-in screen did not behave as expected ({type(error).__name__}): "
                     f"{signin_google.describe(page)}")
    if stopped:
        if stopped["code"] == "signin_failed":
            _failure_mark().write_text("failed", encoding="utf-8")
        return stopped
    return wait_for_linkedin(page, base, 5 if method != "google" else wait_seconds)

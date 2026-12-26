"""Sign in: the person's own window, or a stored sign-in.

A rejected password is never typed twice. A step only the person can do is answered at once; the next call waits for it
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from linkedin_ops import creds, load_guard, paths, security_check, signin_google, store
from linkedin_ops.timings import PAGE_CONTENT_SETTLE_MILLISECONDS

SECOND_TAB_SETTLE_MILLISECONDS = 1000  # 확인용 둘째 탭을 연 뒤
APPROVAL_POLL_MILLISECONDS = 1000  # 승인 여부를 다시 보는 간격
GOOGLE_POPUP_TIMEOUT_MILLISECONDS = 10_000  # Google 창이 뜨는 상한
LOGIN_PATHS = ("/login", "/authwall", "/checkpoint", "/uas/", "/signup")
VERIFICATION_PATH = "/checkpoint/challenge"
SETTLE_SECONDS = 30  # LinkedIn finishing after Google's window closed
STALE_CHECK_SECONDS = 5  # approved in the app, but the page did not move on: look with a second tab
RESEND_SECONDS = 60  # no approval for this long: press LinkedIn's own "send again"
MAXIMUM_RESENDS = 2  # per sign-in
PRESS_RESEND = re.compile(r"다시 받기|재전송|다시 보내기|resend|send again", re.IGNORECASE)
READ_SETTLE_SECONDS = 10  # the same inside a read, which must not hang

ASK_USER = {
    "sign_in_yourself": {
        "ko": "컴퓨터에 LinkedIn 로그인 창을 열었어요. 처음 한 번은 컴퓨터에서 평소 방법으로 로그인해 주세요. "
              "Google, Microsoft, Apple, 이메일 모두 돼요. 그 뒤로는 LinkedIn이 다시 묻기 전까지 휴대폰만으로 돼요.",
        "en": "I opened LinkedIn's sign-in window on the computer. Sign in there once, the way you always do: Google, "
              "Microsoft, Apple or email. After that your phone is enough until LinkedIn asks again."},
    "needs_phone_approval": {
        "ko": "휴대폰에 Google 알림이 갔어요. \"예\"를 눌러 주세요. 숫자를 고르라고 하면 로그인 창에 보이는 숫자를 누르면 돼요.",
        "en": "Google sent a prompt to your phone. Tap Yes; if it asks for a number, tap the one shown in the sign-in window."},
    "needs_linkedin_app_approval": {
        "ko": "휴대폰 LinkedIn 앱에 알림이 갔어요. 앱을 열고 \"예\"를 눌러 주세요. 누르시면 바로 이어서 할게요.",
        "en": "LinkedIn sent a prompt to its phone app. Open the app and tap Yes; I carry on right after."},
    "approval_sent_again": {
        "ko": "알림을 다시 보냈어요. LinkedIn 앱을 열고 새로 온 요청에서 \"예\"를 눌러 주세요. 앞서 온 알림은 무시하셔도 돼요.",
        "en": "I had the prompt sent again. Open the LinkedIn app and tap Yes on the new one; ignore the earlier one."},
    "needs_verification": {
        "ko": "LinkedIn이 본인 확인을 요청했어요. 열린 창에서 확인을 마쳐 주세요. 끝나면 바로 이어서 할게요.",
        "en": "LinkedIn asks for a verification. Finish it in the open window; I carry on right after."},
    "protection_check": {
        "ko": "LinkedIn이 로봇인지 확인하는 화면을 띄웠어요. 제가 대신 누르지 않아요. 컴퓨터에 열린 LinkedIn 창에서 "
              "확인해 주세요. 하루 쉰 다음에 이어서 할게요.",
        "en": "LinkedIn is checking that you are not a robot. I do not answer it. Please finish the check yourself in the "
              "LinkedIn window on the computer. I go on after a day."},
    "finish_in_window": {
        "ko": "로그인 창은 열려 있어요. 남은 단계만 창에서 마쳐 주세요. 끝나면 바로 이어서 할게요.",
        "en": "The sign-in window is open. Finish the last step there; I carry on right after."},
}
SIGNED_IN = {"ok": True, "is_logged_in": True, "summary": "signed in"}


def is_signed_in(page, base: str) -> bool:
    path = urlsplit(page.url).path
    return page.url.startswith(base) and path != "/" and not any(path.startswith(p) for p in LOGIN_PATHS)


def _failure_mark():
    return paths.work_dir("signin_failed")


def _set_failure_mark() -> None:
    _failure_mark().parent.mkdir(parents=True, exist_ok=True)
    _failure_mark().write_text("failed", encoding="utf-8")


def _resend_count_file():
    return paths.work_dir("signin_resends")


def _finish(page) -> dict:
    """Signed in: forget failures and close the sign-in windows left behind (the person would still see them)"""
    _failure_mark().unlink(missing_ok=True)
    _resend_count_file().unlink(missing_ok=True)
    for other in page.context.pages:
        address = urlsplit(other.url)
        if other != page and (address.hostname == signin_google.GOOGLE_HOST
                              or address.hostname == urlsplit(page.url).hostname and address.path.startswith(LOGIN_PATHS)):
            other.close()
    return dict(SIGNED_IN)


def _is_approved_behind_a_stale_page(page, base: str) -> bool:
    """The session can be open while the window still shows the question; the window itself is only moved when it is"""
    tab = page.context.new_page()
    try:
        tab.goto(base + "/feed/", wait_until="domcontentloaded")
        tab.wait_for_timeout(SECOND_TAB_SETTLE_MILLISECONDS)
        is_approved = is_signed_in(tab, base)
    except Exception:  # offline or closed by the person: not proven
        is_approved = False
    finally:
        tab.close()
    if is_approved:
        page.goto(base + "/feed/", wait_until="domcontentloaded")
    return is_approved


def _send_approval_again(page) -> bool:
    counter = _resend_count_file()
    sent = int(counter.read_text(encoding="utf-8")) if counter.exists() else 0
    button = page.get_by_role("button", name=PRESS_RESEND).or_(page.get_by_role("link", name=PRESS_RESEND))
    if sent >= MAXIMUM_RESENDS or not button.count():
        return False
    button.first.click()
    counter.parent.mkdir(parents=True, exist_ok=True)
    counter.write_text(str(sent + 1), encoding="utf-8")
    return True


def _stop(code: str, message: str) -> dict:
    return {"ok": False, "code": code, "is_logged_in": False, "error": message,
            "ask_user": ASK_USER.get(code, ASK_USER["finish_in_window"]),
            "next": f"say ask_user once, then {paths.cli_command()} login --wait 100 "
                    "(notices the sign-in by itself; run it again while they are at it)"}


def security_check_answer() -> dict:
    """로봇 확인 화면: 누르지 않고 재시도도 하지 않음"""
    return {"ok": False, "code": "protection_check", "is_logged_in": False, "pressed": False,
            "error": "LinkedIn is showing a security check; nothing was pressed and nothing is retried",
            "ask_user": ASK_USER["protection_check"], "next": load_guard.WHAT_THE_USER_DOES}


def _stop_for_check() -> dict:
    load_guard.stop_for_check()
    return security_check_answer()


def _password_form(page, secret: dict) -> None:
    page.locator("input[type=email], input[name=session_key], #username").first.fill(secret["user"])
    box = page.locator("input[type=password]:visible").first
    box.fill(secret["password"])
    box.press("Enter")


def _google(page, secret: dict) -> dict | None:
    """LinkedIn's Google button lives in a frame and opens a second window; its screens are walked by signin_google"""
    from playwright.sync_api import TimeoutError  # only in the skill's own environment, so never at module load

    button = page.frame_locator("iframe[src*='accounts.google.com']").first.locator("[role=button]").first
    button.wait_for()
    try:
        with page.context.expect_page(timeout=GOOGLE_POPUP_TIMEOUT_MILLISECONDS) as opened:
            button.click()
    except TimeoutError:  # already signed in to Google: LinkedIn goes on without a window
        return None
    opened.value.bring_to_front()  # a window behind the first one stalls on its loading bar
    return _stop_from(signin_google.drive(opened.value, secret))


def _stop_from(stopped: dict | None) -> dict | None:
    return None if stopped is None else _stop(stopped["code"], stopped["error"])


def _person_step(page) -> str | None:
    """What LinkedIn asks of the person right now; the app confirmation keeps the address at /login/"""
    path = urlsplit(page.url).path
    if path.startswith(VERIFICATION_PATH):
        return "needs_verification"
    is_sign_in = any(path.startswith(p) for p in LOGIN_PATHS)
    return "needs_linkedin_app_approval" if is_sign_in and signin_google.has_linkedin_app_prompt(page) else None


def wait_for_linkedin(page, base: str, wait_seconds: int, known_step: str | None = None) -> dict | None:
    """Signed in > ok; a step the person has not heard of > answered at once; None: nothing happened in time"""
    for second in range(wait_seconds + 1):
        if security_check.has_robot_check(page):
            return _stop_for_check()
        if is_signed_in(page, base):
            return _finish(page)
        step = _person_step(page)
        if step and (step != known_step or second == wait_seconds):
            return _stop(step, "LinkedIn waits for the person")
        if step == "needs_linkedin_app_approval" and second in (STALE_CHECK_SECONDS, RESEND_SECONDS):
            if _is_approved_behind_a_stale_page(page, base):
                return _finish(page)
            if second == RESEND_SECONDS and _send_approval_again(page):
                return {**_stop(step, "no approval arrived; LinkedIn sent the prompt again"),
                        "ask_user": ASK_USER["approval_sent_again"]}
        if second < wait_seconds:
            page.wait_for_timeout(APPROVAL_POLL_MILLISECONDS)
    return None


def _is_on_sign_in_page(page, base: str) -> bool:
    return page.url.startswith(base) and any(urlsplit(page.url).path.startswith(p) for p in LOGIN_PATHS)


def _by_the_person(page, base: str, wait_seconds: int) -> dict:
    """The person signs in on LinkedIn's own screen, any way it offers. The page is left alone while they type"""
    if not _is_on_sign_in_page(page, base):
        page.goto(base + "/login/", wait_until="domcontentloaded")
        page.bring_to_front()
    return (wait_for_linkedin(page, base, wait_seconds, known_step=_person_step(page))
            or _stop("sign_in_yourself", "the sign-in window is open; the user has not finished yet"))


def _continue_open_step(page, base: str, wait_seconds: int) -> dict | None:
    """A step of an earlier call is still open (Google's window, LinkedIn's question): wait for it, never start over"""
    google_window = signin_google.open_window(page)
    if google_window:
        stopped = signin_google.drive(google_window, {}, resume_seconds=max(wait_seconds, 1))
        if stopped:
            return _stop_from(stopped)
        return wait_for_linkedin(page, base, SETTLE_SECONDS)
    step = _person_step(page)
    return wait_for_linkedin(page, base, wait_seconds, known_step=step) if step else None


def run(page, base: str, wait_seconds: int | None = None) -> dict:
    """Open step of an earlier call > open session > the person's window or the stored sign-in"""
    settings = store.settings()
    patience = wait_seconds or 0
    if security_check.has_robot_check(page):
        load_guard.notice_parked_check()
        return security_check_answer()
    if load_guard.is_paused():  # 정지 중: 창을 움직이지 않고 보기만
        return _finish(page) if is_signed_in(page, base) else load_guard.refusal()
    # 점검 뒤에는 저장된 비밀번호를 다시 넣지 않음
    is_by_person = settings["signin_method"] == "manual" or _failure_mark().exists() or load_guard.is_held()
    if is_by_person and _is_on_sign_in_page(page, base):
        return _by_the_person(page, base, patience)
    if not is_by_person:
        continued = _continue_open_step(page, base, patience)
        if continued:
            return continued
    page.goto(base + "/feed/", wait_until="domcontentloaded")
    page.wait_for_timeout(PAGE_CONTENT_SETTLE_MILLISECONDS)
    if is_signed_in(page, base):
        return _finish(page)
    if is_by_person:
        return _by_the_person(page, base, patience)
    return _by_stored_sign_in(page, base, settings, READ_SETTLE_SECONDS if wait_seconds == 0 else SETTLE_SECONDS)


def _by_stored_sign_in(page, base: str, settings: dict, settle_seconds: int) -> dict:
    try:
        secret = creds.load(settings["credential"])
        page.goto(base + "/login/", wait_until="domcontentloaded")
        if settings["signin_method"] == "google":
            stopped = _google(page, secret)
        else:
            _password_form(page, secret)
            stopped = None
    except creds.CredentialError as error:
        return {"ok": False, "code": "credential_missing", "is_logged_in": False, "error": str(error)}
    except Exception as error:  # a changed screen: the person finishes, nothing is typed again
        if security_check.has_robot_check(page):
            return _stop_for_check()
        _set_failure_mark()
        return _stop("signin_screen_changed", f"the sign-in screen did not behave as expected ({type(error).__name__}): "
                     f"{signin_google.describe(page)}")
    if stopped:
        if security_check.has_robot_check(page):
            return _stop_for_check()
        if stopped["code"] == "signin_failed":
            _set_failure_mark()
        return stopped
    result = wait_for_linkedin(page, base, settle_seconds)
    if result is None:
        _set_failure_mark()
        return _stop("signin_failed", "not signed in after submitting")
    return result

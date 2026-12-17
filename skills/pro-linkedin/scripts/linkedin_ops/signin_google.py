"""Google's sign-in screens (English and Korean): which screen is open, what to press, and a masked description for errors"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

PASSWORD_BOX = "input[type=password]:visible"
IDENTIFIER_BOX = "#identifierId"
# Screen kinds in the order they are tested: (kind, url part or None, words that must appear in the page text)
SCREEN_MARKERS = [
    ("passkey", "/challenge/pk", r"passkey|패스키"),
    ("passkey", None, r"use your passkey|패스키를 사용"),
    ("phone_prompt", None, r"check your (phone|tablet)|sent a notification|휴대전화를 확인|알림을 보냈"),
    ("second_step_list", None, r"choose how you want to sign in|로그인 방법을 선택|로그인 방법 선택"),
    ("other_way_list", None, r"enter your password|비밀번호 입력|비밀번호를 입력"),
]
PRESS_TRY_ANOTHER_WAY = re.compile(r"try another way|다른 방법", re.IGNORECASE)
PRESS_ENTER_PASSWORD = re.compile(r"enter your password|비밀번호 입력|비밀번호를 입력", re.IGNORECASE)
PRESS_TAP_YES = re.compile(r"tap .?yes|휴대전화 또는 태블릿에서|예.{0,3}탭", re.IGNORECASE)
LINKEDIN_APP_PROMPT = re.compile(r"linkedin app|check your phone|approve (the )?sign.?in|"
                                 r"링크드인 앱|LinkedIn 앱|앱에서 .{0,10}(확인|승인)", re.IGNORECASE)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
POLL_MILLISECONDS = 1000
MINIMUM_SECONDS = 20  # least time given to the screens even when the caller does not want to wait


def page_text(page) -> str:
    try:
        return " ".join(page.inner_text("body").split())
    except Exception:  # the page is navigating
        return ""


def classify(url: str, text: str) -> str:
    """Screen kind: passkey, other_way_list, second_step_list, phone_prompt, password, identifier or unknown"""
    for kind, url_part, words in SCREEN_MARKERS:
        if (url_part is None or url_part in url) and re.search(words, text, re.IGNORECASE):
            return kind
    return "unknown"


def describe(page) -> str:
    """Masked description for an error: address path, kind and button labels; never account names or typed text"""
    labels = []
    try:
        for label in page.locator("button, [role=button], [role=link], a").all_inner_texts()[:8]:
            label = EMAIL.sub("<email>", " ".join(label.split()))[:30]
            if label and label not in labels:
                labels.append(label)
    except Exception:  # the page is navigating
        pass
    return f"path {urlsplit(page.url).path}, buttons {labels}"


def has_linkedin_app_prompt(page) -> bool:
    return bool(LINKEDIN_APP_PROMPT.search(page_text(page)))


def _press(page, pattern) -> bool:
    for target in (page.get_by_role("button", name=pattern), page.get_by_role("link", name=pattern),
                   page.get_by_text(pattern)):
        if target.count():
            target.first.click()
            return True
    return False


def drive(popup, secret: dict, wait_seconds: int) -> dict | None:
    """The window closing in the middle of a step means Google accepted the sign-in"""
    try:
        return _walk(popup, secret, wait_seconds)
    except Exception:
        if popup.is_closed():
            return None
        raise


def _walk(popup, secret: dict, wait_seconds: int) -> dict | None:
    """Walk Google's screens until the window closes (None) or a person must act ({code, error}).

    Passkey > Try another way > Enter your password > password > second step list > Tap Yes on the phone
    """
    typed_password = prompted = False
    for _ in range(max(wait_seconds, MINIMUM_SECONDS)):
        popup.wait_for_timeout(POLL_MILLISECONDS)
        if popup.is_closed():
            return None
        kind = classify(popup.url, page_text(popup))
        if popup.locator(PASSWORD_BOX).count() and not typed_password:
            popup.locator(PASSWORD_BOX).first.fill(secret["password"])
            popup.locator("#passwordNext button, button:has-text('Next'), button:has-text('다음')").first.click()
            typed_password = True
        elif kind == "passkey":
            _press(popup, PRESS_TRY_ANOTHER_WAY)
        elif kind == "other_way_list" and not typed_password:
            _press(popup, PRESS_ENTER_PASSWORD)
        elif kind == "second_step_list":
            # first-step chooser (no password typed yet): password option first; afterwards the phone tap
            if typed_password or not _press(popup, PRESS_ENTER_PASSWORD):
                _press(popup, PRESS_TAP_YES)
        elif kind == "phone_prompt":
            prompted = True  # keep waiting: the window closes by itself once the person taps Yes
    if prompted:
        return {"code": "needs_phone_approval",
                "error": "Google sent a prompt to the phone: tap Yes on the phone (or tablet), then run login --wait"}
    return {"code": "signin_screen_changed", "error": f"Google's screen did not lead anywhere: {describe(popup)}"}

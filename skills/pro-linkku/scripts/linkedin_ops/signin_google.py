"""Google's sign-in screens (English and Korean): which screen is open, what to press, and a masked description for errors"""
from __future__ import annotations

import re
from urllib.parse import urlsplit
from linkedin_ops.screen_words import (
    LINKEDIN_APP_PROMPT, PRESS_CONTINUE, PRESS_ENTER_PASSWORD, PRESS_NOT_NOW, PRESS_OTHER_ACCOUNT, PRESS_TAP_YES, PRESS_TRY_ANOTHER_WAY, SCREEN_MARKERS)

PASSWORD_BOX = "input[type=password]:visible"
IDENTIFIER_BOX = "#identifierId"
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
POLL_MILLISECONDS = 1000
STUCK_SECONDS = 20  # an unknown screen that stays this long is handed to the person
GOOGLE_HOST = "accounts.google.com"


def page_text(page) -> str:
    try:
        return " ".join(page.inner_text("body").split())
    except Exception:  # the page is navigating
        return ""


def classify(url: str, text: str) -> str:
    """Screen kind from SCREEN_MARKERS, or unknown"""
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


def open_window(page):
    """Google's window left open by an earlier call, or None"""
    return next((p for p in page.context.pages if urlsplit(p.url).hostname == GOOGLE_HOST), None)


def drive(popup, secret: dict, resume_seconds: int | None = None) -> dict | None:
    """The window closing in the middle of a step means Google accepted the sign-in"""
    try:
        return _walk(popup, secret, resume_seconds)
    except Exception:
        if popup.is_closed():
            return None
        raise


def _pick_account(popup, user: str) -> None:
    account = popup.locator(f'[data-identifier="{user.lower()}"]').or_(popup.get_by_text(user, exact=True))
    if account.count():
        account.first.click()
    else:
        _press(popup, PRESS_OTHER_ACCOUNT)


def _walk(popup, secret: dict, resume_seconds: int | None) -> dict | None:
    """Walk Google's screens until the window closes (None) or a person must act ({code, error}).

    Account > passkey > Try another way > password > second step > Tap Yes on the phone > offers: Not now
    resume_seconds: the person already knows what to do; type nothing, wait this long for them
    """
    is_resumed = resume_seconds is not None
    typed_user = typed_password = is_resumed
    seconds_stuck = 0
    kind = "unknown"
    while seconds_stuck < (resume_seconds if is_resumed else STUCK_SECONDS):
        popup.wait_for_timeout(POLL_MILLISECONDS)
        seconds_stuck += 1
        if popup.is_closed():
            return None
        kind = classify(popup.url, page_text(popup))
        if kind == "rejected":
            return {"code": "signin_failed", "error": "Google did not accept the stored password"}
        if popup.locator(PASSWORD_BOX).count() and not typed_password:
            popup.locator(PASSWORD_BOX).first.fill(secret["password"])
            popup.locator("#passwordNext button, button:has-text('Next'), button:has-text('다음')").first.click()
            typed_password, seconds_stuck = True, 0
        elif popup.locator(f"{IDENTIFIER_BOX}:visible").count() and not typed_user:
            popup.locator(IDENTIFIER_BOX).fill(secret["user"])
            popup.locator("#identifierNext button").click()
            typed_user, seconds_stuck = True, 0
        elif kind == "offer":
            _press(popup, PRESS_NOT_NOW)
        elif kind == "account_list":
            _pick_account(popup, secret["user"])
        elif kind == "confirm":
            _press(popup, PRESS_CONTINUE)
        elif kind == "passkey":
            _press(popup, PRESS_TRY_ANOTHER_WAY)
        elif kind == "other_way_list" and not typed_password:
            _press(popup, PRESS_ENTER_PASSWORD)
        elif kind == "second_step_list":
            # first-step chooser (no password typed yet): password option first; afterwards the phone tap
            if typed_password or not _press(popup, PRESS_ENTER_PASSWORD):
                _press(popup, PRESS_TAP_YES)
        elif kind == "phone_prompt" and not is_resumed:
            break  # tell the person at once; the next call waits for them
    if kind == "phone_prompt":
        return {"code": "needs_phone_approval", "error": "Google sent a prompt to the phone"}
    return {"code": "signin_screen_changed", "error": f"Google's screen did not lead anywhere: {describe(popup)}"}

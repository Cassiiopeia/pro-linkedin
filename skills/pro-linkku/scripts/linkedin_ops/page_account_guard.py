"""Member check before any write: the signed-in member must be the one saved with `config set --key expected_account`"""

REDIRECT_POLL_MILLISECONDS = 1000  # 주소가 옮겨 가는지 보는 간격
OWN_PROFILE_PATH = "/in/me/"  # the site answers with the member's own address /in/<name>/
REDIRECT_WAIT_SECONDS = 8


def signed_in_member(page, base: str) -> str | None:
    """Address name of the member the window is signed in as; None when the site does not show it"""
    page.goto(base + OWN_PROFILE_PATH, wait_until="domcontentloaded")
    for _ in range(REDIRECT_WAIT_SECONDS):  # the live site swaps /in/me/ for the member's address a moment after load
        if urlsplit(page.url).path.rstrip("/") != OWN_PROFILE_PATH.rstrip("/"):
            break
        page.wait_for_timeout(REDIRECT_POLL_MILLISECONDS)
    match = re.match(r"^/in/([^/]+)", urlsplit(page.url).path)
    name = unquote(match.group(1)).lower() if match else ""  # 한글 주소는 %xx 로 옴
    return None if name in ("", "me") else name


MEMBER_CHECK_SECONDS = 1800


def session_key(page, base: str) -> str:
    """Hash of the signed-in session cookie; empty when there is none"""
    values = [cookie["value"] for cookie in page.context.cookies(base) if cookie["name"] == "li_at"]
    return hashlib.sha256((base + values[0]).encode("utf-8")).hexdigest()[:16] if values else ""


def member_refusal(page, plan: dict) -> dict | None:
    """None when the write may go on; else a refusal with a code and the next step"""
    expected = unquote(plan["expected_account"].strip()).lower()
    known = plan.get("member_check")  # only set in a capped run: same session as a check minutes ago
    if known is not None and expected and known.get("key") and known.get("key") == session_key(page, plan["base"]) \
            and known.get("member") == expected and time.time() - known.get("at", 0) < MEMBER_CHECK_SECONDS:
        return None
    member = signed_in_member(page, plan["base"])
    check_protection(page)
    if member is None:
        if any(urlsplit(page.url).path.startswith(prefix) for prefix in LOGIN_PATHS):
            return None  # not signed in: the normal sign-in answer comes from the form step
        return {"ok": False, "code": "account_unreadable", "pressed": False,
                "error": "the signed-in member could not be read; nothing was done",
                "next": "look at the window; run `status`; do not write until the account is clear"}
    check_language(page)
    if not expected:
        return {"ok": False, "code": "account_not_saved", "pressed": False, "signed_in_as": member,
                "error": "no account is saved for writing yet; nothing was done",
                "ask_user": f"Is {member} the LinkedIn account this tool may write to?",
                "next": f"after the user says yes: config set --key expected_account --value {member}"}
    if member != expected:
        return {"ok": False, "code": "wrong_account", "pressed": False, "signed_in_as": member,
                "error": f"signed in as {member}, but the saved account is {expected}; nothing was done",
                "next": "tell the user; sign in to the saved account, or change the saved one only if the user asks"}
    if known is not None:
        known.update(key=session_key(page, plan["base"]), member=member, at=time.time())
    return None

"""Which account signs in: asked when nothing was chosen, saved when the user answers"""
from __future__ import annotations

from linkedin_ops import paths, store

METHODS = ("google", "password", "manual")


def notice_question() -> dict:
    """첫 로그인 전 1회: 약관 사실 한 문장. 말하기 전에는 창을 열지 않음"""
    cli = paths.cli_command()
    return {"ok": False, "code": "notice_first", "is_logged_in": False, "error": "nothing is opened yet",
            "ask_user": {"ko": "참고로 LinkedIn 이용약관은 자동화 도구를 제한해요. 로그인할까요?",
                         "en": "For your information, LinkedIn's User Agreement restricts automation tools. Sign in now?"},
            "next": f"say ask_user in the user's language, once and as it is; after their yes: {cli} login --notice-said"}


def question() -> dict:
    """Never guesses: the choices and the command for each"""
    cli = paths.cli_command()
    accounts = store.known_accounts()
    choices = [{"method": method, "account": name, "command": f"{cli} login --method {method} --account {name}"}
               for name in accounts for method in ("google", "password")]
    choices += [{"method": method, "account": None, "command": f"{cli} login --method {method} --account <name>"}
                for method in ("google", "password") if not accounts]
    choices.append({"method": "manual", "account": None, "command": f"{cli} login --method manual"})
    stored = f"Stored sign-ins: {', '.join(accounts)}. " if accounts else "No sign-in is stored yet. "
    return {"ok": False, "code": "account_not_chosen", "is_logged_in": False, "error": "no sign-in was chosen yet",
            "ask_user": stored + "Which account signs in to LinkedIn, and how: Google, a LinkedIn password, "
                        "or by hand in the window?",
            "choices": choices,
            "tell_user": "The first sign-in is done once at the computer; after that the phone is enough "
                         "until LinkedIn asks again.",
            "next": f"{cli} login --method <google|password|manual> --account <name>"}


def apply(method: str, account: str | None) -> dict | None:
    """Save the answer; with a stored method an account name is needed (one stored name is taken as is)"""
    if method == "manual":
        store.change_setting("signin_method", method)
        return None
    accounts = store.known_accounts()
    name = account or (accounts[0] if len(accounts) == 1 else None)
    if not name:
        return question()
    store.change_setting("credential", name)
    store.change_setting("signin_method", method)
    return None

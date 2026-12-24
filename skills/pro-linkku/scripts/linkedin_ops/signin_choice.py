"""Sign-ins that later run by themselves: offered on request, saved when the user answers"""
from __future__ import annotations

from linkedin_ops import paths, store

METHODS = ("google", "password", "manual")


def question() -> dict:
    """Never guesses: the choices and the command for each"""
    cli = paths.cli_command()
    accounts = store.known_accounts()
    choices = [{"method": "manual", "account": None, "command": f"{cli} login --method manual"}]
    choices += [{"method": method, "account": name, "command": f"{cli} login --method {method} --account {name}"}
                for name in accounts or ["<name>"] for method in ("google", "password")]
    stored = f"Stored sign-ins: {', '.join(accounts)}. " if accounts else "No sign-in is stored yet. "
    return {"ok": False, "code": "account_not_chosen", "is_logged_in": False, "error": "the user has not answered yet",
            "ask_user": stored + "Sign in yourself in the window (Google, Microsoft, Apple or email), or store a Google or "
                        "LinkedIn password so that later sign-ins run by themselves?",
            "choices": choices,
            "next": f"{cli} login"}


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

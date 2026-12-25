"""Sign-ins that later run by themselves: offered on request, saved when the user answers"""
from __future__ import annotations

from linkedin_ops import paths, store

METHODS = ("google", "password", "manual")


def question() -> dict:
    """Never guesses: the choices and the command for each"""
    cli = paths.cli_command()
    accounts = store.known_accounts()
    choices = [{"method": "manual", "account": None, "command": f"{cli} login --method manual"}]
    choices += [{"method": method, "account": name, "command": f'{cli} login --method {method} --account {name} --said "THEIR WORDS"'}
                for name in accounts or ["<name>"] for method in ("google", "password")]
    stored = f"Stored sign-ins: {', '.join(accounts)}. " if accounts else "No sign-in is stored yet. "
    return {"ok": False, "code": "account_not_chosen", "is_logged_in": False, "error": "the user has not answered yet",
            "ask_user": stored + "Sign in yourself in the window (Google, Microsoft, Apple or email), or store a Google or "
                        "LinkedIn password so that later sign-ins run by themselves?",
            "choices": choices,
            "next": f"{cli} login"}


def needs_yes(method: str, account: str | None) -> dict:
    """Says what a stored sign-in changes and how to take it back; nothing is changed before the yes"""
    cli, name = paths.cli_command(), account or "<name>"
    return {"ok": False, "code": "needs_yes", "is_logged_in": False, "error": "nothing was changed",
            "changes": f"saves signin_method={method} and credential={name} in {paths.config_file()}; later logins type the "
                       "password stored in the system keychain into LinkedIn's sign-in page",
            "undo": f"{cli} login --method manual, then {cli} cred remove {name}",
            "ask_user": "Shall later sign-ins run by themselves with a password kept in this computer's keychain? "
                        "Signing in yourself in the window needs none of this, and you can switch back at any time.",
            "next": f'only after their yes: {cli} login --method {method} --account {name} --said "THEIR WORDS"'}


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

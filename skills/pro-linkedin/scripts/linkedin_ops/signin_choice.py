"""Which account signs in: asked when nothing was chosen, saved when the user answers"""
from __future__ import annotations

from linkedin_ops import paths, store

METHODS = ("google", "password", "manual")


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

"""Sign-in secrets live in the operating system's keychain; settings only hold the entry's name"""
from __future__ import annotations

import getpass
import json
from pathlib import Path

from linkedin_ops import paths, store

SERVICE = "pro-linkedin"


class CredentialError(ValueError):
    def __init__(self, message: str, code: str = "bad_input", next_step: str | None = None):
        super().__init__(message)
        self.code, self.next_step = code, next_step


def _keyring():
    try:
        import keyring
    except ImportError as error:
        raise CredentialError("the keyring package is missing; run `pro-linkedin setup`") from error
    return keyring


def save(name: str, user: str, password: str) -> None:
    if not name or not user or not password:
        raise CredentialError("a credential needs a name, a user and a password")
    try:
        _keyring().set_password(SERVICE, name, json.dumps({"user": user, "password": password}))
    except CredentialError:
        raise
    except Exception as error:  # no usable keychain on this machine
        raise CredentialError(f"the system keychain refused the entry ({type(error).__name__}); "
                              "use the manual sign-in method") from error


def load(name: str) -> dict:
    raw = _keyring().get_password(SERVICE, name) if name else None
    if not raw:
        raise CredentialError(f"no stored credential named {name!r}", "credential_missing",
                              f"{paths.cli_command()} cred set {name or '<name>'}  (the user runs this in their own terminal)")
    return json.loads(raw)


def command(args) -> dict:
    if args.action == "remove":
        _keyring().delete_password(SERVICE, args.name)
        store.remember_account(args.name, is_removed=True)
        return {"summary": f"{args.name} removed"}
    if args.action == "check":
        load(args.name)
        return {"summary": f"{args.name} is stored"}
    if args.from_file:
        path = Path(args.from_file)
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        save(args.name, data.get("user", ""), data.get("password", ""))
        store.remember_account(args.name)
        path.unlink()
        return {"summary": f"{args.name} stored; the input file was deleted"}
    try:
        user = input("account (email): ").strip()
        password = getpass.getpass("password (not shown): ")
    except EOFError as error:
        raise CredentialError("no terminal to type into; the user runs this command, or passes --from-file") from error
    save(args.name, user, password)
    store.remember_account(args.name)
    return {"summary": f"{args.name} stored"}

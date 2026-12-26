"""Every setting that is not a number limit, in one table: default, choices, and when a change needs the person's yes
config.json holds the chosen values; a new setting is one row here plus the place that reads it. Numbers are in limits.py"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Setting:
    name: str
    default: str | bool  # a bool default makes it an on/off setting
    choices: tuple[str, ...] = ()
    # (new value, "" when removed; settings now) > what gets looser, in the person's words; None: no yes needed
    loosening: Callable[[str, dict], str | None] | None = None

    @property
    def is_switch(self) -> bool:
        return isinstance(self.default, bool)


def _automatic_signin(after: str, now: dict) -> str | None:
    if after in ("", "manual", now["signin_method"]):
        return None
    return f"로그인 방식 {now['signin_method']} > {after}: 이후 로그인은 저장해 둔 비밀번호를 자동 입력 (되돌리기: signin_method manual)"


def _other_stored_sign_in(after: str, now: dict) -> str | None:
    if now["signin_method"] == "manual" or after in ("", now["credential"]):
        return None
    return f"자동 로그인에 쓰는 저장 계정 {now['credential'] or '없음'} > {after}"


def _other_writing_account(after: str, now: dict) -> str | None:
    if not now["expected_account"] or after == now["expected_account"]:
        return None
    return f"글을 쓰는 계정 {now['expected_account']} > {after or '없음'}"


AUDIENCES = ("anyone", "connections")
TABLE = {setting.name: setting for setting in (
    Setting("browser_profile", "default"),
    Setting("signin_method", "manual", choices=("manual", "google", "password"), loosening=_automatic_signin),
    Setting("credential", "", loosening=_other_stored_sign_in),
    Setting("github_credential", ""),
    Setting("post_visibility", "connections", choices=AUDIENCES),
    Setting("post_comments", "connections", choices=(*AUDIENCES, "off")),
    Setting("expected_account", "", loosening=_other_writing_account),  # address name writes go to (/in/<name>/)
    Setting("headed", True),
    Setting("audience", False),
)}

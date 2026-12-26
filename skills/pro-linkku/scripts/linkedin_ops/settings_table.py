"""Every setting that is not a number limit, in one table: default, choices, and when a change needs the person's yes
config.json holds the chosen values; a new setting is one row here plus the place that reads it. Numbers are in limits.py
The site and README say each setting with the words of its row (site/feature_sections.py)"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Words:
    """How the site and README show one setting"""
    order: int  # place in the list, small first
    ko_say: str  # what a person says to change it
    en_say: str
    ko_title: str = ""  # empty for a number limit: its own label is the title
    en_title: str = ""
    is_on_site: bool = True  # false: in the README table only


@dataclass(frozen=True)
class Setting:
    name: str
    default: str | bool  # a bool default makes it an on/off setting
    words: Words | None  # None: not listed for people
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
    Setting("browser_profile", "default",
            Words(90, "회사용 프로필로 바꿔", "Use my work profile", ko_title="쓰는 브라우저 프로필", en_title="Browser profile")),
    Setting("signin_method", "manual",
            Words(80, "구글 계정으로 로그인해", "Sign in with Google", ko_title="로그인하는 방법", en_title="How to sign in"), choices=("manual", "google", "password"),
            loosening=_automatic_signin),
    Setting("credential", "", None, loosening=_other_stored_sign_in),
    Setting("github_credential", "", None),
    Setting("post_visibility", "connections",
            Words(60, "앞으로 글은 모두에게 보이게 해", "Make my posts public from now on", ko_title="글을 1촌만 볼지 모두 볼지", en_title="Who sees your posts"),
            choices=AUDIENCES),
    Setting("post_comments", "connections",
            Words(70, "댓글은 1촌만 달게 해", "Only connections can comment", ko_title="댓글을 누가 달 수 있는지", en_title="Who can comment"),
            choices=(*AUDIENCES, "off")),
    Setting("expected_account", "",
            Words(110, "이 계정에서만 작업해", "Work only on this account", ko_title="쓰는 계정", en_title="Which account"),
            loosening=_other_writing_account),  # address name writes go to (/in/<name>/)
    Setting("headed", True,
            Words(100, "창 숨기고 해", "Hide the window", ko_title="작업 창 보이기", en_title="Show the window")),
    Setting("audience", False,
            Words(120, "내 인맥이 반응하는 글을 살펴봐", "Look at what my network reacts to", ko_title="내 네트워크 분석", en_title="Learn from your network")),
)}


@dataclass(frozen=True)
class VoiceSetting:
    """One part of how the user writes; config.json `voice` holds it (the `voice` command)"""
    name: str
    is_list: bool  # true: items are added and removed one by one
    words: Words


# 순서 = voice show 가 답하는 순서
VOICE = {setting.name: setting for setting in (
    VoiceSetting("language", False,
                 Words(20, "글은 영어로 써", "Write in English", ko_title="글 쓰는 언어", en_title="Language")),
    VoiceSetting("tone", False,
                 Words(10, "말투는 존댓말로 짧게 해", "Keep it short and polite", ko_title="말투", en_title="Tone")),
    VoiceSetting("rules", True,
                 Words(30, "이모지는 쓰지 마", "No emoji", ko_title="지킬 규칙", en_title="Writing rules")),
    VoiceSetting("banned", True,
                 Words(40, "‘혁신’ 같은 말은 빼 줘", "Never say 'game changer'", ko_title="빼고 싶은 말", en_title="Words to leave out")),
)}

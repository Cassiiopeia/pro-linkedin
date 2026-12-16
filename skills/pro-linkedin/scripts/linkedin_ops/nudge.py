"""프로젝트 작업 중 글감 제안: 작업 보고 끝에 한 줄 또는 아무 말 없음. 한도는 코드가 정함
처음 맞는 순간에 한 줄로 한 번만 허락을 물음(싫다 = 영구 끔). 조건 7개: 켬(opt-in), 작업 세션당 1회, 하루 1회·주 3회, 최근 글 뒤 3일 침묵, 같은 일 두 번 없음, 뺀 종류 제외, 회사·비공개 저장소는 허락 있을 때만"""
from __future__ import annotations

import datetime as dt
import hashlib
import re

from linkedin_ops import backlog, post_kinds

STATE_NAME = "nudge_state"
MAX_PER_DAY = 1
MAX_PER_WEEK = 3
QUIET_DAYS_AFTER_POST = 3  # 글을 올린 뒤 이 일수 동안은 제안하지 않음
ANSWERS = "[응 / 나중에 / 이런 건 빼 줘]"
CONSENT_LINE = "이런 글감, 가끔 알려 드릴까요?  [응 / 싫어요]"  # 처음 한 번만 묻는 허락
CONTROL_VALUES = ("on", "off", "mute", "allow", "status")


def state() -> dict:
    """켬 여부, 제안 기록(날짜·세션·일 키), 뺀 종류, 허락한 저장소"""
    return {"is_on": False, "has_asked_consent": False, "shown": [], "muted_kinds": [], "allowed_repos": [], **backlog.load(STATE_NAME, {})}


def _occasion_key(title: str) -> str:
    return hashlib.sha1(" ".join(title.lower().split()).encode("utf-8")).hexdigest()[:8]


def _days_ago(day: str, today: dt.date) -> int:
    return (today - dt.date.fromisoformat(day)).days


def _recent_post_blocks(rows: list[dict], today: dt.date) -> bool:
    return any(r.get("status") == "posted" and r.get("posted_at") and _days_ago(r["posted_at"], today) < QUIET_DAYS_AFTER_POST
               for r in rows)


def _is_repo_blocked(repo: str, is_private: bool, current: dict) -> bool:
    """회사 소속 또는 비공개 저장소는 그 저장소에 대한 허락(allow)이 있어야 함"""
    chosen = backlog.options()
    is_company = repo.lower() in [folder.lower() for folder in chosen["company_folders"]]
    return (is_company or is_private) and repo.lower() not in [name.lower() for name in current["allowed_repos"]]


def silent_reason(current: dict, rows: list[dict], occasion: dict, today: dt.date) -> str:
    """말하지 않는 이유 (빈 문자열이면 말해도 됨). 첫 번째로 걸린 조건"""
    shown = current["shown"]
    if not current["is_on"]:
        return "off"
    if occasion["session"] and any(s.get("session") == occasion["session"] for s in shown):
        return "already_once_this_session"
    if sum(_days_ago(s["date"], today) == 0 for s in shown) >= MAX_PER_DAY:
        return "already_today"
    if sum(_days_ago(s["date"], today) < 7 for s in shown) >= MAX_PER_WEEK:
        return "week_limit"
    if _recent_post_blocks(rows, today):
        return "posted_recently"
    if any(s["key"] == occasion["key"] for s in shown):
        return "same_occasion_before"
    if post_kinds.kind_of({"category": occasion["category"], "source": "session", "detail": {}}) in current["muted_kinds"]:
        return "kind_muted"
    if occasion["repo"] and _is_repo_blocked(occasion["repo"], occasion["is_private"], current):
        return "repository_not_allowed"
    return ""


def nudge(title: str, category: str, repo: str = "", is_private: bool = False, session: str = "",
          today: dt.date | None = None) -> dict:
    """방금 끝난 일 1건 > 말할지 판단. 말하면 글감을 backlog 에 저장하고 한 줄을 돌려줌 (보고서 끝에만 붙임)"""
    today = today or dt.date.today()
    current, rows = state(), backlog.listed(limit=10_000)
    occasion = {"key": _occasion_key(title), "category": category, "repo": repo, "is_private": is_private, "session": session}
    if not current["has_asked_consent"]:
        # 첫 번째로 맞는 순간: 글감은 말하지 않고 허락만 한 줄로 물음 (싫다 > control off, 다시 묻지 않음)
        if occasion["repo"] and _is_repo_blocked(occasion["repo"], occasion["is_private"], current):
            return {"say": None, "silent_because": "repository_not_allowed"}
        current["has_asked_consent"] = True
        current["shown"].append({"date": today.isoformat(), "key": "consent", "session": session, "id": ""})
        backlog.save(STATE_NAME, current)
        return {"say": CONSENT_LINE, "is_consent_question": True,
                "answers": {"응": "topics nudge --status on", "싫어요": "topics nudge --status off (never asked again)"}}
    reason = silent_reason(current, rows, occasion, today)
    if reason:
        return {"say": None, "silent_because": reason}
    kind = post_kinds.kind_of({"category": category, "source": "session", "detail": {}})
    # 저장소 이름은 말·글감에 쓰지 않음 (이름이 제목에 있으면 "이 프로젝트"로 바꿈)
    if repo:
        title = re.sub(re.escape(repo), "이 프로젝트", title, flags=re.IGNORECASE)
    # 글감 저장 (응·나중에를 받을 자리)
    from linkedin_ops import sources
    backlog.add([sources.topic("session", title, today.isoformat(), project=repo)])
    row = next(r for r in backlog.listed(limit=10_000) if r["title"] == " ".join(title.split())[:140] and r["source"] == "session")
    backlog.change(row["id"], category=category)
    current["shown"].append({"date": today.isoformat(), "key": occasion["key"], "session": session, "id": row["id"]})
    backlog.save(STATE_NAME, current)
    phrase = post_kinds.kinds()[kind]["say"]["ko"]
    return {"say": f"{title}, {phrase} 쓸 만해요. 초안 써 둘까요?  {ANSWERS}", "id": row["id"], "kind": kind,
            "answers": {"응": "start the post flow with this id", "나중에": "topics set --id ID --status later --reason ... --missing ...",
                        "이런 건 빼 줘": f"topics nudge --status mute --category {category}"}}


def control(action: str, category: str = "", repo: str = "") -> dict:
    """켜기(on) · 끄기(off, 허락을 물은 것으로 침)  · 종류 빼기(mute) · 저장소 허락(allow) · 상태(status)"""
    current = state()
    if action == "on":
        current["is_on"] = True
        current["has_asked_consent"] = True
    elif action == "off":
        current["is_on"] = False
        current["has_asked_consent"] = True  # 끄면 다시 묻지 않음. 켜는 것은 본인이 말할 때만
    elif action == "mute":
        kind = post_kinds.kind_of({"category": category, "source": "session", "detail": {}})
        current["muted_kinds"] = sorted({*current["muted_kinds"], kind})
    elif action == "allow":
        current["allowed_repos"] = sorted({*current["allowed_repos"], repo})
    backlog.save(STATE_NAME, current)
    return {"nudge": {key: current[key] for key in ("is_on", "muted_kinds", "allowed_repos")},
            "shown_total": len(current["shown"])}

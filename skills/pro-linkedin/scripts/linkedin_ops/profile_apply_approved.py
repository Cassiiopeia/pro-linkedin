"""approved.json > apply entries. Only the items the person said yes to, on the account that was read, within a day"""
from __future__ import annotations

import time
from datetime import datetime

from linkedin_ops import store

APPROVAL_VALID_SECONDS = 24 * 3600
APPLIED_FILE = "approved-applied.json"
# 승인 항목의 section > (action, 값 이름). 다른 section 은 아직 쓰지 않음
TEXT_SECTIONS = {"headline": ("headline-edit", "headline"), "about": ("about-edit", "about")}
# 승인 목록으로만 쓰는 동작 (직접 만든 계획이나 prepare 로는 못 씀)
APPROVED_ONLY_ACTIONS = tuple(action for action, _ in TEXT_SECTIONS.values())


def refusal(code: str, error: str, next_step: str) -> dict:
    return {"ok": False, "code": code, "summary": error, "error": error, "next": next_step}


def is_expired(yes_at: str, now: float | None = None) -> bool:
    try:
        said = datetime.fromisoformat(str(yes_at).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return True  # 시각을 못 읽으면 오래된 것으로 봄
    return (time.time() if now is None else now) - said > APPROVAL_VALID_SECONDS


def account_refusal(account: str) -> dict | None:
    """쓰기 계정 <-> 승인 때 읽은 계정. 실제 로그인 계정은 폼을 열 때 다시 대조"""
    expected = str(store.settings().get("expected_account") or "").strip().lower()
    if not expected:  # 처음 쓰기: 읽은 계정이 본인 것인지 묻고 저장
        return refusal("account_not_saved", f"no account is saved for writing yet; the profile that was read is {account}; nothing was written",
                       f"ask the user whether {account} is theirs; after a yes: config set --key expected_account --value {account}, then the same command again")
    if expected != str(account).strip().lower():
        return refusal("wrong_account", f"the approved list is for {account}, but the account saved for writing is {expected}; "
                       "nothing was written", "tell the user; do not change the saved account unless the user asks")
    return None


def by_hand_refusal(entries: list[dict]) -> dict:
    """실제 사이트의 헤드라인·소개: 복사할 글과 붙여 넣을 곳 (아무것도 쓰지 않음)"""
    from linkedin_ops import recommend_items, recommend_talk
    saved = store.read_json(store.work_folder() / "recommend.json", {})
    sections = {action: section for section, (action, _) in TEXT_SECTIONS.items()}
    rows = [{"section": sections[e["action"]], "text": next(iter(e["values"].values()))} for e in entries]
    hand = recommend_talk.by_hand([row for row in rows if row["text"]], recommend_items.load_rules(), saved.get("language", "en"))
    return {**refusal("not_learned", "headline and About cannot be written on the real site yet; nothing was written",
                      "show say as it is; never say it was done"), **hand}


def _applied_keys() -> list[str]:
    return store.read_json(store.work_folder() / APPLIED_FILE, [])


def remember_applied(entries: list[dict]) -> None:
    """이미 넣은 승인 항목은 다음 목록에서 뺌 (같은 글도 새 yes 면 다시 가능)"""
    done = [e["approval_key"] for e in entries if e["status"] == "done" and e.get("approval_key")]
    if done:
        store.write_json(store.work_folder() / APPLIED_FILE, sorted({*_applied_keys(), *done}))


def load_approved() -> tuple[list[dict], dict, dict | None]:
    """(apply entries, what the saved plan keeps, refusal)"""
    from linkedin_ops import approvals
    data, why = approvals.load()
    if why:
        return [], {}, refusal("not_approved", why, "recommend final")
    if any(is_expired(item["yes_at"]) for item in data["items"]):
        return [], {}, refusal("approval_expired", "a yes is older than 24 hours; nothing was written", "show the items again and ask")
    stopped = account_refusal(data["account"])
    if stopped:
        return [], {}, stopped
    entries, not_yet, applied = [], [], _applied_keys()
    for item in data["items"]:
        key = f"{item['hash']} {item['yes_at']}"
        if key in applied:
            continue
        if item["section"] not in TEXT_SECTIONS:
            not_yet.append({"id": item["id"], "section": item["section"]})
            continue
        action, name = TEXT_SECTIONS[item["section"]]
        after = "" if item["op"] == "remove" else item["after"] or ""
        entries.append({"action": action, "values": {name: after}, "before": {name: item["before"] or ""}, "approval_key": key})
    meta = {"account": data["account"], "approved_code": data["code"], "not_yet": not_yet}
    return entries, meta, None


def run_refusal(state: dict) -> dict | None:
    """실행과 resume 직전: 계정, 승인 목록 변경, 24시간"""
    if time.time() - state.get("created", 0) > APPROVAL_VALID_SECONDS:
        return refusal("approval_expired", "the yes is older than 24 hours; nothing was written", "show the plan again and ask")
    if state.get("account"):
        stopped = account_refusal(state["account"])
        if stopped:
            return stopped
    if state.get("approved_code"):
        _, meta, stopped = load_approved()
        if stopped:
            return stopped
        if meta["approved_code"] != state["approved_code"]:
            return refusal("approval_changed", "the approved list changed after this plan was shown; nothing was written",
                           "profile apply --approved, show it again and ask")
    return None

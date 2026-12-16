"""recommend: three proposals at a time, the person decides each; only a yes to the shown text goes into approved.json
Nothing is written to any site here. Silence or "I don't know" never adds an item"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from linkedin_ops import approvals, profile_check, recommend_items, store

LIST_FILE = "recommend.json"
DECISIONS_FILE = "recommend-decisions.json"
ANSWERS = ("yes", "change", "no", "later")


def _decisions() -> dict:
    return store.read_json(store.work_folder() / DECISIONS_FILE, {})


def _saved() -> dict:
    return store.read_json(store.work_folder() / LIST_FILE, {"items": []})


def _decision_for(item: dict, account: str, decided: dict) -> dict:
    """다른 계정의 답은 무시, 지금 글이 바뀐 항목의 yes 는 무효"""
    decision = decided.get(item["id"], {})
    if decision.get("account") != account:
        return {}
    if decision.get("before") != item["before"]:
        return {k: v for k, v in decision.items() if k != "yes_at"}
    return decision


def _is_settled(decision: dict, later_days: int) -> bool:
    answer = decision.get("answer")
    if answer == "no" or decision.get("yes_at"):
        return True
    return answer == "later" and (dt.date.today() - dt.date.fromisoformat(decision["date"])).days < later_days


def _card(item: dict, decision: dict) -> dict:
    """휴대폰 한 화면 분량: 무엇, 왜, 지금 글, 새 글, 고를 말"""
    after = decision.get("after", item["after"])
    needs_text = item["op"] != "remove" and not after
    return {"id": item["id"], "what": item["what"], "why": item["why"], "now": item["before"], "new": after,
            "needs_text": needs_text, "answer_with": "change / no / later" if needs_text else "yes / change / no / later"}


def show(rules: dict) -> dict:
    saved, decided = _saved(), _decisions()
    mine = {i["id"]: _decision_for(i, saved.get("account", ""), decided) for i in saved["items"]}
    open_items = [i for i in saved["items"] if not _is_settled(mine[i["id"]], rules["later_days"])]
    cards = [_card(i, mine[i["id"]]) for i in recommend_items.next_round(open_items, rules["round_size"])]
    if not cards:
        return {"ok": True, "items": [], "left": 0, "summary": "nothing to do now", "next": "say so and stop; recommend final if something was chosen"}
    return {"ok": True, "items": cards, "left": len(open_items) - len(cards),
            "summary": f"{len(cards)} to talk through, {len(open_items) - len(cards)} more after these",
            "next": "for an item with needs_text write the text from the found facts (recommend draft --id ID --value TEXT), "
                    "show now > new, then record the answer: recommend decide --id ID --answer yes|change|no|later (\"I don't know\" = later)"}


def propose(data: dict, facts: dict | None, language: str, level: str | None, source: str) -> dict:
    profile = data.get("snapshot", data)
    level = level or profile_check.detect_level(profile, profile_check.load_rules())
    items = recommend_items.Proposals(profile, facts, language, data.get("not_read", []), level).build()
    store.write_json(store.work_folder() / LIST_FILE, {"account": data.get("account", ""), "profile_read": source, "items": items})
    return {**show(recommend_items.load_rules()), "level": level, "unread_sections": data.get("not_read", [])}


def decide(item_id: str, answer: str, value: str | None) -> dict:
    """yes covers the text shown now; change and draft replace the text and void an earlier yes"""
    saved = _saved()
    item = next((i for i in saved["items"] if i["id"] == item_id), None)
    if not item:
        return {"ok": False, "code": "unknown_item", "error": "no recommendation with this id", "next": "recommend"}
    decided = _decisions()
    account = saved.get("account", "")
    decision = _decision_for(item, account, decided)
    after = decision.get("after", item["after"])
    if answer in ("change", "draft"):
        if not value:
            return {"ok": False, "code": "bad_args", "error": f"{answer} needs --value with the new text"}
        is_changed = answer == "change" or decision.get("answer") == "change"
        decision = {"after": value, "answer": "change" if is_changed else None}
    elif answer == "yes":
        if item["op"] != "remove" and not after:
            return {"ok": False, "code": "needs_text", "error": "there is no text to say yes to yet", "next": "recommend draft, show it, then ask"}
        decision = {"after": after, "answer": "change" if decision.get("answer") == "change" else "yes",
                    "yes_at": dt.datetime.now().isoformat(timespec="seconds")}
    else:
        decision = {"after": after, "answer": answer}
    decided[item_id] = {**decision, "account": account, "before": item["before"], "date": dt.date.today().isoformat()}
    store.write_json(store.work_folder() / DECISIONS_FILE, decided)
    pending = answer in ("change", "draft")
    return {"ok": True, "id": item_id, "answer": answer, "card": _card(item, decided[item_id]) if pending else None,
            "summary": "new text: show it and ask again" if pending else "recorded; nothing was written to the profile"}


def final() -> dict:
    """Only items with a yes, before > after; writes approved.json for apply"""
    saved, decided = _saved(), _decisions()
    answered = [(i, _decision_for(i, saved.get("account", ""), decided)) for i in saved["items"]]
    chosen = [{**{k: i[k] for k in ("id", "section", "op", "before")}, **{k: d[k] for k in ("after", "answer", "yes_at")}}
              for i, d in answered if d.get("yes_at")]
    if not chosen:
        approvals.path().unlink(missing_ok=True)
        return {"ok": True, "items": [], "summary": "nothing chosen; nothing can be written"}
    if not saved.get("account"):
        return {"ok": False, "code": "no_account", "error": "these recommendations were not made from a `profile read`",
                "next": "profile read, then recommend again"}
    record = approvals.write(saved["account"], saved["profile_read"], chosen)
    return {"ok": True, "code_to_confirm": record["code"], "path": str(approvals.path()),
            "items": [{"id": i["id"], "now": i["before"], "new": i["after"]} for i in chosen],
            "summary": f"{len(chosen)} items chosen; nothing was written",
            "next": "show now > new in the chat; any item can still be taken out (decide no, then final again). "
                    "Offer both: the person copies the texts in, or gives the one yes to write them"}


def recommend_command(args) -> dict:
    if args.action in ("decide", "draft"):
        answer = "draft" if args.action == "draft" else args.answer
        if not args.id or not answer:
            return {"ok": False, "code": "bad_args", "error": "recommend decide needs --id and --answer; draft needs --id and --value"}
        return decide(args.id, answer, args.value)
    if args.action == "final":
        return final()
    if args.action == "more":
        return show(recommend_items.load_rules())
    raw = sys.stdin.read() if args.input == "-" else Path(args.input).expanduser().read_text(encoding="utf-8")
    facts = json.loads(Path(args.facts).expanduser().read_text(encoding="utf-8")) if args.facts else None
    return propose(json.loads(raw), facts, args.lang, args.level, args.input)

"""recommend: three proposals at a time, the person decides each; only a yes to the shown text goes into approved.json
Nothing is written to any site here. Silence or "I don't know" never adds an item"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

from linkedin_ops import approvals, profile_check, recommend_items, store

LIST_FILE = "recommend.json"
DECISIONS_FILE = "recommend-decisions.json"
HAS_TWO_VERSIONS = ("headline", "about")  # 처음부터 서로 다른 글 2개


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


def _options(item: dict, decision: dict) -> list[str]:
    return decision.get("options") or [t for t in [decision.get("after", item["after"])] if t]


def _is_to_write(item: dict, decision: dict) -> bool:
    return item["kind"] == "text" and not _options(item, decision)


def _card(item: dict, decision: dict, rules: dict, language: str) -> dict:
    """휴대폰 한 화면 분량: 무엇, 왜, 지금 글, 새 글, 고를 말"""
    options = _options(item, decision)
    shape = "pick" if len(options) > 1 else "question" if item["kind"] == "question" and not options else "remove" if item["kind"] == "remove" else "text"
    return {"id": item["id"], "what": item["what"], "why": item["why"], "now": item["before"],
            "new": options if len(options) > 1 else (options[0] if options else ""), "answer_with": rules["answer_with"][language][shape]}


def show(rules: dict) -> dict:
    """This round: cards with something to show, and apart from them the texts still to be written"""
    saved, decided = _saved(), _decisions()
    language = saved.get("language", "en")
    mine = {i["id"]: _decision_for(i, saved.get("account", ""), decided) for i in saved["items"]}
    open_items = [i for i in saved["items"] if not _is_settled(mine[i["id"]], rules["later_days"])]
    chosen = recommend_items.next_round(open_items, rules["round_size"])
    cards = [_card(i, mine[i["id"]], rules, language) for i in chosen if not _is_to_write(i, mine[i["id"]])]
    to_write = [{"id": i["id"], "what": i["what"], "now": i["before"], "facts": i["facts"],
                 "versions": 2 if i["section"] in HAS_TWO_VERSIONS else 1} for i in chosen if _is_to_write(i, mine[i["id"]])]
    left_out = saved.get("left_out", [])
    result = {"ok": True, "items": cards, "to_write": to_write, "left": len(open_items) - len(chosen),
              "left_out": rules["left_out"][language].format(names=", ".join(left_out)) if left_out else ""}
    if to_write:
        return {**result, "summary": f"{len(to_write)} texts to write before showing",
                "next": "write them from facts only (recommend draft --id ID --value TEXT, repeat --value for each version), "
                        "then recommend more; never show to_write to the person"}
    if not cards:
        return {**result, "summary": "nothing to do now", "next": "say so and stop; recommend final if something was chosen"}
    return {**result, "summary": f"{len(cards)} to talk through, {result['left']} more after these",
            "next": "show what, why, now > new and answer_with; record the person's words: recommend decide --id ID --answer \"...\""}


def propose(data: dict, facts: dict | None, language: str, level: str | None, source: str) -> dict:
    profile = data.get("snapshot", data)
    level = level or profile_check.detect_level(profile, profile_check.load_rules())
    proposals = recommend_items.Proposals(profile, facts, language, data.get("not_read", []), level)
    items = proposals.build()
    store.write_json(store.work_folder() / LIST_FILE, {"account": data.get("account", ""), "profile_read": source, "language": language,
                                                       "left_out": proposals.left_out, "items": items})
    return {**show(proposals.rules), "level": level, "unread_sections": data.get("not_read", [])}


def read_answer(item: dict, typed: str, rules: dict) -> tuple[str | None, int | None]:
    """Typed words (네, 네 2, 고칠래, 빼, 그대로, 나중에) > (answer, picked version); 지우는 항목의 "빼"는 yes"""
    words = rules["remove_answers" if item["kind"] == "remove" else "answers"]
    number = re.search(r"\d", typed)
    word = re.sub(r"[\d번.\s!]", "", typed).lower()
    return next((answer for answer, said in words.items() if word in said), None), int(number.group()) if number else None


def decide(item_id: str, typed: str, values: list[str] | None, is_draft: bool = False) -> dict:
    """yes covers the text shown now; change and draft replace the text and void an earlier yes"""
    saved, rules = _saved(), recommend_items.load_rules()
    item = next((i for i in saved["items"] if i["id"] == item_id), None)
    if not item:
        return {"ok": False, "code": "unknown_item", "error": "no recommendation with this id", "next": "recommend"}
    answer, pick = ("draft", None) if is_draft else read_answer(item, typed, rules)
    if not answer:
        return {"ok": False, "code": "unknown_answer", "error": "not one of the offered words", "next": "ask again with answer_with"}
    decided = _decisions()
    account = saved.get("account", "")
    decision = _decision_for(item, account, decided)
    options = _options(item, decision)
    if answer in ("change", "draft"):
        if not values:
            return {"ok": False, "code": "bad_args", "error": f"{answer} needs --value with the new text"}
        if is_draft and item["section"] in HAS_TWO_VERSIONS and len(set(values)) < 2:
            return {"ok": False, "code": "needs_two", "error": "write two different versions: --value A --value B"}
        is_changed = answer == "change" or decision.get("answer") == "change"
        decision = {"options": values, "answer": "change" if is_changed else None}
    elif answer == "yes":
        if item["kind"] != "remove" and not options:
            return {"ok": False, "code": "needs_text", "error": "there is no text to say yes to yet", "next": "recommend draft, show it, then ask"}
        if len(options) > 1 and pick not in range(1, len(options) + 1):
            return {"ok": False, "code": "needs_pick", "error": "which version? ask for its number"}
        after = options[(pick or 1) - 1] if options else ""
        decision = {"after": after, "options": [after] if after else [], "answer": "change" if decision.get("answer") == "change" else "yes",
                    "yes_at": dt.datetime.now().isoformat(timespec="seconds")}
    else:
        decision = {"options": options, "answer": answer}
    decided[item_id] = {**decision, "account": account, "before": item["before"], "date": dt.date.today().isoformat()}
    store.write_json(store.work_folder() / DECISIONS_FILE, decided)
    pending = answer in ("change", "draft")
    return {"ok": True, "id": item_id, "answer": answer,
            "card": _card(item, decided[item_id], rules, saved.get("language", "en")) if pending else None,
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
        is_draft = args.action == "draft"
        if not args.id or not (is_draft or args.answer):
            return {"ok": False, "code": "bad_args", "error": "recommend decide needs --id and --answer; draft needs --id and --value"}
        return decide(args.id, args.answer or "", args.value, is_draft)
    if args.action == "final":
        return final()
    if args.action == "more":
        return show(recommend_items.load_rules())
    raw = sys.stdin.read() if args.input == "-" else Path(args.input).expanduser().read_text(encoding="utf-8")
    facts = json.loads(Path(args.facts).expanduser().read_text(encoding="utf-8")) if args.facts else None
    return propose(json.loads(raw), facts, args.lang, args.level, args.input)

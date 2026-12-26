"""recommend: three proposals at a time, the person decides each; only a yes to the shown text goes into approved.json
Nothing is written to any site here. Silence or "I don't know" never adds an item"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from linkedin_ops.input_text import read_input
from linkedin_ops import approvals, natural, paths, profile_check, recommend_items, store
from linkedin_ops import recommend_talk as talk

LIST_FILE = "recommend.json"
DECISIONS_FILE = "recommend-decisions.json"
HAS_TWO_VERSIONS = ("headline", "about")  # 근거가 둘이면 각도가 다른 글 2개, 하나면 1개
PROSE_KINDS = ("headline", "about")  # 나머지 칸은 경력 규칙으로 검사


def _decisions() -> dict:
    return store.read_json(store.work_folder() / DECISIONS_FILE, {})


def _saved() -> dict:
    return store.read_json(store.work_folder() / LIST_FILE, {"items": []})


def _decision_for(item: dict, account: str, decided: dict) -> dict:
    """다른 계정의 답은 무시, 지금 글이 바뀐 항목의 yes 는 무효"""
    decision = decided.get(item["id"], {})
    if decision.get("account") != account:
        decision = {}
    elif decision.get("before") != item["before"]:
        dropped = ("yes_at",) if decision.get("answer") == "never" else ("yes_at", "answer")  # 새 사정: no·later 는 다시 물을 수 있음
        decision = {k: v for k, v in decision.items() if k not in dropped}
    # 숫자 공개 여부는 계정 단위: 한 번 답하면 다른 항목에서 다시 묻지 않음
    shared = decided.get(f"numbers:{account}", {})
    if not shared:
        return decision
    if "options" in decision and shared.get("blocked"):
        decision = {**decision, "options": [o for o in decision["options"] if not talk.numbers(o) & set(shared["blocked"])]}
    return {**decision, **shared}


def _is_settled(decision: dict, later_days: int) -> bool:
    answer = decision.get("answer")
    if answer == "never" or decision.get("yes_at"):
        return True
    # no 와 later 는 메모: 기간이 지나면 다시 나올 수 있음
    return answer in ("no", "later") and (dt.date.today() - dt.date.fromisoformat(decision["date"])).days < later_days


def _is_to_write(item: dict, decision: dict) -> bool:
    return item["kind"] in ("text", "award") and not talk.options_of(item, decision)


def _open_items(saved: dict, decided: dict, rules: dict) -> tuple[list[dict], dict]:
    mine = {i["id"]: _decision_for(i, saved.get("account", ""), decided) for i in saved["items"]}
    return [i for i in saved["items"] if not _is_settled(mine[i["id"]], rules["later_days"])], mine


def _shown_card(saved: dict, item: dict, decision: dict, rules: dict) -> dict:
    """같은 근거 줄은 처음 나온 항목에만. 나머지는 "근거 보여 줘"로 확인"""
    card = talk.card(item, decision, rules, saved.get("language", "en"))
    seen = saved.setdefault("shown_basis", {})
    card["basis"] = [line for line in card["basis"] if seen.setdefault(line, item["id"]) == item["id"]]
    return card


def show(rules: dict) -> dict:
    """This round: cards with something to show, and apart from them the texts still to be written"""
    saved = _saved()
    language = saved.get("language", "en")
    open_items, mine = _open_items(saved, _decisions(), rules)
    chosen = recommend_items.next_round(open_items, rules["round_size"])
    cards = [_shown_card(saved, i, mine[i["id"]], rules) for i in chosen if not _is_to_write(i, mine[i["id"]])]
    store.write_json(store.work_folder() / LIST_FILE, saved)  # 어느 근거를 보여 줬는지 기억
    to_write = [{"id": i["id"], "what": i["what"], "now": i["before"], "facts": i["facts"], "blocked_numbers": mine[i["id"]].get("blocked", []),
                 "versions": "1 or 2" if i["section"] in HAS_TWO_VERSIONS else 1} for i in chosen if _is_to_write(i, mine[i["id"]])]
    result = {"ok": True, "items": cards, "to_write": to_write, "left": len(open_items) - len(chosen),
              "left_out": talk.left_out_sentence(saved.get("left_out", []), rules, language)}
    if to_write:
        return {**result, "summary": f"{len(to_write)} texts to write before showing",
                "next": "write them from facts only (recommend draft --id ID --value TEXT, repeat --value for a second angle only when the facts give one; --source for a claim "
                        "with no number in it; --said for the person's own words that carry a number), then recommend more; never show to_write "
                        "to the person. Keep company work, own project and hackathon in separate sentences. A headline says who the person is"}
    if not cards:
        return {**result, "summary": "nothing to do now", "next": "say so and stop; recommend final if something was chosen"}
    return {**result, "summary": f"{len(cards)} to talk through, {result['left']} more after these",
            "next": "show what, why or say, now > new, basis, answer_with; record the person's words: recommend decide --id ID --answer \"...\""}


def propose(data: dict, facts: dict | None, language: str, level: str | None, source: str) -> dict:
    profile = data.get("snapshot", data)
    level = level or profile_check.detect_level(profile, profile_check.load_rules())
    proposals = recommend_items.Proposals(profile, facts, language, data.get("not_read", []), level)
    items = proposals.build()
    paths.keep_former(store.work_folder() / LIST_FILE)  # a read never loses the earlier list
    store.write_json(store.work_folder() / LIST_FILE, {"account": data.get("account", ""), "profile_read": source, "language": language,
                                                       "left_out": proposals.left_out, "items": items,
                                                       # 헤드라인·소개를 고칠 때 보여 줄 지금 글 (약하지 않아 항목이 없어도)
                                                       "texts": {name: profile[name] for name in ("headline", "about") if profile.get(name)}})
    opening = talk.opening(data.get("sections", {}), _open_items(_saved(), _decisions(), proposals.rules)[0], proposals.rules, language)
    return {"opening": opening, **show(proposals.rules), "level": level, "unread_sections": data.get("not_read", [])}


def _refuse_draft(item: dict, values: list[str], decision: dict, rules: dict, said: list[str], is_wish_public: bool) -> dict | None:
    """새 글 검사: 각도 2개, 근거 없는 숫자, 밝히지 않기로 한 숫자"""
    if item["section"] in HAS_TWO_VERSIONS and len(values) > 1:
        if talk.are_alike(values[0], values[1], rules):
            return {"ok": False, "code": "too_alike", "error": "the same facts in another order; use two angles (what was built / who uses it, "
                                                               "or what the person said they want next)"}
    # 우리가 쓰는 글에만 거부 (본인이 쓴 글은 알려만 줌): 가운뎃점, "직접", 이직 희망, 번역 말투
    own_words = "\n".join([*said, *(row["value"] for row in item["facts"])])
    kind = item["section"] if item["section"] in PROSE_KINDS else "experience"
    problems = [p for value in values for p in natural.check(value, own_words, kind, {"wish"} if is_wish_public else set())]
    if problems:
        return {"ok": False, "code": "not_natural", "problems": problems,
                "error": "rewrite the text; a job wish needs its own yes first (ask, then draft again with --wish-public)"}
    if item["section"] == "headline" and any(value.rstrip(" .!").endswith("니다") for value in values):
        return {"ok": False, "code": "headline_sentence", "error": "a headline is a noun phrase; it never ends in a sentence (~습니다)"}
    unsourced = sorted({n for value in values for n in talk.unsourced_numbers(item, value, said)})
    if unsourced:
        return {"ok": False, "code": "no_source", "error": f"no fact has these numbers: {', '.join(unsourced)}"}
    blocked = sorted({n for value in values for n in talk.numbers(value) if n in decision.get("blocked", [])})
    if blocked:
        return {"ok": False, "code": "number_private", "error": f"the person keeps these numbers private: {', '.join(blocked)}"}
    return None


def decide(item_id: str, typed: str, values: list[str] | None, is_draft: bool = False, sources: list[str] | None = None,
           said: list[str] | None = None, is_wish_public: bool = False) -> dict:
    """yes covers the text shown now; change and draft replace the text and void an earlier yes"""
    saved, rules = _saved(), recommend_items.load_rules()
    item = next((i for i in saved["items"] if i["id"] == item_id), None)
    if not item:
        return {"ok": False, "code": "unknown_item", "error": "no recommendation with this id", "next": "recommend"}
    if not is_draft and talk.is_basis_request(typed):
        return {"ok": True, "id": item_id, "basis": talk.basis(item, _decision_for(item, saved.get("account", ""), _decisions()), rules,
                                                              saved.get("language", "en"))}
    decided = _decisions()
    account, language = saved.get("account", ""), saved.get("language", "en")
    decision = _decision_for(item, account, decided)
    options = talk.options_of(item, decision)
    is_number_question = bool(talk.private_numbers(item, options, decision))
    answer, pick = ("draft", None) if is_draft else talk.read_answer(item, typed, rules, is_number_question)
    if not answer:
        return {"ok": False, "code": "unknown_answer", "error": "not one of the offered words", "next": "ask again with answer_with"}
    kept = {k: decision[k] for k in ("sources", "said") if k in decision}
    shared = decided.get(f"numbers:{account}", {"public": [], "blocked": []})
    if answer == "draft":
        refusal = {"ok": False, "code": "bad_args", "error": "draft needs --value"} if not values else _refuse_draft(item, values, decision, rules, said or [], is_wish_public)
        if refusal:
            return refusal
        changed = {**kept, "options": values, "sources": sources or [], "said": said or [], "answer": "change" if decision.get("answer") == "change" else None}
    elif is_number_question and answer != "later":
        numbers = talk.private_numbers(item, options, decision)
        is_public = answer == "yes"
        shared["public" if is_public else "blocked"] += numbers
        decided[f"numbers:{account}"] = shared
        changed = {**kept, "options": options if is_public else [o for o in options if not talk.numbers(o) & set(numbers)]}
    elif answer == "change":
        if not values:
            return {"ok": False, "code": "bad_args", "error": "change needs --value with the person's own text"}
        changed = {**kept, "options": values, "sources": [], "said": [], "answer": "change"}
        shared["public"] += sorted(talk.numbers(" ".join(values)))  # 본인이 쓴 숫자
        decided[f"numbers:{account}"] = shared
    elif answer == "yes":
        if item["kind"] != "remove" and not options:
            return {"ok": False, "code": "needs_text", "error": "there is no text to say yes to yet", "next": "recommend draft, show it, then ask"}
        if len(options) > 1 and pick not in range(1, len(options) + 1):
            return {"ok": False, "code": "needs_pick", "error": "which version? ask for its number"}
        after = options[(pick or 1) - 1] if options else ""
        changed = {**kept, "after": after, "options": [after] if after else [], "answer": "change" if decision.get("answer") == "change" else "yes",
                   "yes_at": dt.datetime.now().isoformat(timespec="seconds")}
    else:
        changed = {**kept, "options": options, "answer": None if answer == "open" else answer, "words": typed}
    decided[item_id] = {**changed, "account": account, "before": item["before"], "date": dt.date.today().isoformat()}
    store.write_json(store.work_folder() / DECISIONS_FILE, decided)
    is_pending = not changed.get("yes_at") and changed.get("answer") not in ("no", "later", "never")
    card = _shown_card(saved, item, _decision_for(item, account, decided), rules) if is_pending and not _is_to_write(item, _decision_for(item, account, decided)) else None
    return {"ok": True, "id": item_id, "answer": answer, "card": card,
            "summary": "show the card and ask again" if is_pending else "recorded; nothing was written to the profile"}


def final() -> dict:
    """Only items with a yes, before > after; writes approved.json for apply"""
    saved, decided = _saved(), _decisions()
    answered = [(i, _decision_for(i, saved.get("account", ""), decided)) for i in saved["items"]]
    chosen = [{**{k: i[k] for k in ("id", "section", "op", "before")}, **{k: d[k] for k in ("after", "answer", "yes_at")}}
              for i, d in answered if d.get("yes_at")]
    rules, language = recommend_items.load_rules(), saved.get("language", "en")
    left = len(_open_items(saved, decided, rules)[0])
    say = talk.closing(chosen, {i["id"]: i for i in saved["items"]}, left, rules, language)
    if not chosen:
        approvals.path().unlink(missing_ok=True)
        return {"ok": True, "items": [], "say": say, "summary": "nothing chosen; nothing can be written"}
    if not saved.get("account"):
        return {"ok": False, "code": "no_account", "error": "these recommendations were not made from a `profile read`",
                "next": "profile read, then recommend again"}
    record = approvals.write(saved["account"], saved["profile_read"], chosen)
    return {"ok": True, "code_to_confirm": record["code"], "path": str(approvals.path()),
            "items": [{"id": i["id"], "now": i["before"], "new": i["after"]} for i in chosen],
            "say": say, "left": left, "summary": f"{len(chosen)} items chosen; nothing was written",
            "next": "show say and ask its question; nothing is written before the person's final yes. "
                    "Any item can still be taken out (decide no, then final again)"}


def recommend_command(args) -> dict:
    if args.action in ("decide", "draft"):
        is_draft = args.action == "draft"
        if not args.id or not (is_draft or args.answer):
            return {"ok": False, "code": "bad_args", "error": "recommend decide needs --id and --answer; draft needs --id and --value"}
        return decide(args.id, args.answer or "", args.value, is_draft, args.source, args.said, args.wish_public)
    if args.action == "final":
        return final()
    if args.action == "more":
        return show(recommend_items.load_rules())
    raw = read_input(args.input)
    facts = json.loads(Path(args.facts).expanduser().read_text(encoding="utf-8")) if args.facts else None
    return propose(json.loads(raw), facts, args.lang, args.level, args.input)

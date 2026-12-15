"""자랑하기 plan: facts the user gave > post text + card spec + matching profile section entry, as one plan file
Text only from the user's facts (no invented number, people tagged only when named); the ad check runs on the post"""
import json
import re
import sys
from pathlib import Path

from linkedin_ops import adcheck

TYPES_FILE = Path(__file__).with_name("brag_types.json")
NUMBER_PATTERN = re.compile(r"\d[\d,.]*")


def load_types() -> dict:
    return json.loads(TYPES_FILE.read_text(encoding="utf-8"))


def _missing_facts(post_type: dict, facts: dict) -> list[str]:
    return [key for key in post_type["required"] if not str(facts.get(key, "")).strip()]


def _post_text(post_type: dict, facts: dict, language: str, types: dict) -> str:
    """Opening line, then one line per fact the user gave (how, hard, thanks, link); empty facts add no line"""
    lines = [post_type["opening"][language].format(**{key: str(facts.get(key, "")).strip() for key in ("what", "organizer")})]
    for key in ("how", "hard", "thanks", "link"):
        value = str(facts.get(key, "")).strip()
        if value and key in post_type["required"] + post_type["optional"]:
            lines.append(types["line_labels"][key][language].format(**{key: value}))
    people = [str(name).strip() for name in facts.get("named_people", []) if str(name).strip()]
    if people:
        lines.append(("함께한 분: " if language == "ko" else "With: ") + ", ".join(people))
    return "\n".join(lines)


def _invented_numbers(text: str, facts: dict) -> list[str]:
    """Numbers in the post that none of the user's facts contain"""
    source = " ".join(str(value) for value in facts.values())
    return [number for number in NUMBER_PATTERN.findall(text) if number not in source]


def _section_entry(post_type: dict, facts: dict) -> dict | None:
    """Matching profile section: field > value from the facts (fields the user did not give are left out)"""
    section = post_type["section"]
    if not section:
        return None
    fields = {field: str(facts[source]).strip() for field, source in section["fields"].items() if str(facts.get(source, "")).strip()}
    return {"section": section["name"], "fields": fields, "action": "add"}


def _card_spec(plan_input: dict, facts: dict, max_words: int) -> dict | None:
    card = plan_input.get("card")
    if not card:
        return None
    text = str(card.get("text") or facts.get("what", "")).strip()
    words = len(text.split())
    problem = f"card text has {words} words; at most {max_words}" if words > max_words else None
    return {"template": card.get("template", "topic"), "text": text, "ground": card.get("ground"),
            "proof_image": card.get("proof_image"), "size": [1200, 627], "problem": problem}


def build_plan(plan_input: dict) -> dict:
    """facts > plan: missing facts come back as questions; otherwise post + card + section entry + undo steps"""
    types = load_types()
    type_name, language = plan_input.get("type"), plan_input.get("language", "ko")
    if type_name not in types["types"]:
        return {"ok": False, "code": "unknown_brag_type", "summary": f"type must be one of {', '.join(types['types'])}",
                "next": "ask the user which kind of news it is"}
    post_type, facts = types["types"][type_name], plan_input.get("facts", {})
    missing = _missing_facts(post_type, facts)
    if missing:
        questions = [types["questions"].get(key, {}).get(language, key) for key in missing]
        return {"ok": False, "code": "brag_facts_missing", "summary": "missing: " + ", ".join(missing),
                "missing": missing, "ask_user": questions, "next": "ask the user these, then run `brag plan` again"}
    text = _post_text(post_type, facts, language, types)
    invented = _invented_numbers(text, facts)
    if invented:
        return {"ok": False, "code": "invented_number", "summary": "post has numbers the user did not give: " + ", ".join(invented), "next": "remove them"}
    ad = adcheck.check_text(text)
    card = _card_spec(plan_input, facts, types["card_max_words"])
    section = _section_entry(post_type, facts)
    steps = [{"step": "post", "undo": "delete the post"}]
    if section:
        steps.append({"step": "profile_section", "undo": "remove the entry again"})
    warnings = (["sounds_like_an_ad"] if ad["is_ad_like"] else []) + ([card["problem"]] if card and card["problem"] else [])
    return {"ok": not warnings, "code": "ok" if not warnings else "brag_plan_needs_changes", "type": type_name, "language": language,
            "post": {"text": text, "ad_check": ad, "tagged_people": [str(n) for n in facts.get("named_people", [])]},
            "card": card, "section_entry": section, "steps": steps, "warnings": warnings,
            "summary": f"{type_name} plan: post, " + ("card, " if card else "") + (f"section {section['section']}" if section else "no profile section"),
            "next": "show the preview (post, card, section entry) and ask for one yes; nothing is published before that"}


def brag_command(args) -> dict:
    """brag plan: the user's facts (JSON) in, one plan out"""
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    return build_plan(json.loads(raw))

"""자랑하기: `plan` gives the checked facts, structure, section entry and card spec; `check` tests the post the agent wrote
The agent writes the post in the user's voice; Python only holds the facts and tests the finished text"""
import json
import re
import sys
from pathlib import Path

from linkedin_ops.input_text import read_input
from linkedin_ops import adcheck, natural

TYPES_FILE = Path(__file__).with_name("brag_types.json")
DIGIT_RUN = re.compile(r"\d+")
URL_PATTERN = re.compile(r"https?://\S+")
HANDLE_PATTERN = re.compile(r"@[\w.]+")
EMOJI_PATTERN = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⬆✅]")
FACT_KEYS = ("what", "organizer", "moment", "how", "hard", "solved", "learned", "thanks", "date", "link", "team", "own_words")
# 목록으로 받는 사실 (FACT_KEYS 밖의 유일한 허용 키)
LIST_FACT_KEY = "named_people"


def load_types() -> dict:
    return json.loads(TYPES_FILE.read_text(encoding="utf-8"))


def clean_facts(raw_facts: dict) -> dict:
    """Only known keys with non-empty text; named_people as a clean list"""
    facts = {key: str(raw_facts[key]).strip() for key in FACT_KEYS if str(raw_facts.get(key, "")).strip()}
    people = [str(name).strip() for name in raw_facts.get("named_people", []) if str(name).strip()]
    return {**facts, **({"named_people": people} if people else {})}


def fact_warnings(raw_facts: dict) -> list[str]:
    """쓰지 않는 facts 키 > 키 이름이 담긴 경고"""
    unknown = sorted(set(raw_facts) - set(FACT_KEYS) - {LIST_FACT_KEY})
    return [f"facts.{key} is not used; put it in one of: {', '.join(FACT_KEYS)}" for key in unknown]


def facts_text(facts: dict) -> str:
    return " ".join(" ".join(value) if isinstance(value, list) else value for value in facts.values())


DATE_PATTERN = re.compile(r"^(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?$")


def format_date_ko(date: str) -> str:
    """2026-11 > 2026년 11월, 2026-11-03 > 2026년 11월 3일, 2026 > 2026년 (other text stays as is)"""
    found = DATE_PATTERN.match(date.strip())
    if not found:
        return date
    year, month, day = found.groups()
    return f"{year}년" + (f" {int(month)}월" if month else "") + (f" {int(day)}일" if day else "")


def section_entry(post_type: dict, facts: dict) -> dict | None:
    """Matching profile section: field > value from the facts (fields the user did not give are left out)"""
    section = post_type["section"]
    if not section:
        return None
    fields = {field: facts[source] for field, source in section["fields"].items() if source in facts}
    return {"section": section["name"], "fields": fields, "action": "add"}


def card_spec(plan_input: dict, post_type: dict, facts: dict, max_words: int) -> dict | None:
    """Own 1200x627 card: chip, large result line, project, date, photo or screenshot, same ground as the banner"""
    card = plan_input.get("card")
    if not card:
        return None
    headline = str(card.get("headline") or facts.get("what", "")).strip()
    words = len(headline.split())
    return {"type": plan_input["type"], "chip": post_type["chip"], "headline": headline,
            "project": str(card.get("project", "")).strip(), "date": format_date_ko(facts.get("date", "")) if plan_input.get("language", "ko") == "ko" else facts.get("date", ""),
            "image": card.get("image"), "ground": card.get("ground"), "tone": card.get("tone", "auto"),
            "problem": f"card line has {words} words; at most {max_words}" if words > max_words else None}


def unknown_type(type_name, types: dict) -> dict | None:
    """The answer that names the types there are, for a `type` that is none of them"""
    if type_name in types["types"]:
        return None
    return {"ok": False, "code": "unknown_brag_type", "summary": f"type must be one of {', '.join(types['types'])}",
            "next": "ask the user which kind of news it is"}


def build_plan(plan_input: dict) -> dict:
    """facts > plan: missing required facts come back as questions; otherwise structure + section entry + card + undo steps"""
    types = load_types()
    type_name, language = plan_input.get("type"), plan_input.get("language", "ko")
    refused = unknown_type(type_name, types)
    if refused:
        return refused
    post_type, facts = types["types"][type_name], clean_facts(plan_input.get("facts", {}))
    missing = [key for key in post_type["required"] if key not in facts]
    if missing:
        return {"ok": False, "code": "brag_facts_missing", "summary": "missing: " + ", ".join(missing), "missing": missing,
                "ask_user": [types["questions"][key][language] for key in missing],
                "next": "ask the user these, then run `brag plan` again"}
    # 사실이 하나뿐일 때 도움이 되는 것만 묻는다 (배운 점·감사는 캐묻지 않음)
    ask_for_better_post = [types["questions"][key][language] for key in ("how", "solved")
                           if key in post_type["optional"] and key not in facts]
    # 이야기 하나뿐인 글: 쓰기 전에 질문 1개 더
    is_one_fact = not any(key in facts for key in EXTRA_FACT_KEYS)
    one_more_question = ask_for_better_post[0] if is_one_fact and ask_for_better_post else None
    section = section_entry(post_type, facts)
    card = card_spec(plan_input, post_type, facts, types["card_max_words"])
    steps = [{"step": "post", "undo": "delete the post"}] + ([{"step": "profile_section", "undo": "remove the entry again"}] if section else [])
    return {"ok": not (card and card["problem"]), "code": "ok" if not (card and card["problem"]) else "brag_plan_needs_changes",
            "type": type_name, "language": language, "facts": facts, "structure": post_type["structure_parts"],
            "writing_rule": post_type["rule"], "ask_for_better_post": ask_for_better_post, "one_more_question": one_more_question, "section_entry": section, "card": card,
            "steps": steps, "summary": f"{type_name}: facts checked, " + (f"section {section['section']}" if section else "no profile section"),
            "next": ("first ask `one_more_question` once (no answer: go on without it), then " if one_more_question else "")
            + "write the post in the user's voice (SKILL.md, Writing a 자랑하기 post), run `brag check`, then show the preview"}


# 이야기(what, hard, solved) 말고 글에 더해지는 사실
EXTRA_FACT_KEYS = ("moment", "how", "learned", "thanks", "date", "link", "organizer", "team")


def _first_line(text: str) -> str:
    return text.strip().split("\n", 1)[0]


def check_text(text: str, facts: dict, language: str = "ko", said: str = "", is_wish_public: bool = False,
               inside_numbers: list | None = None, is_numbers_public: bool = False) -> dict:
    """Finished post vs. the facts: numbers and dates, names, links, length, form labels, emoji, boasting, ad check"""
    rules, source = load_types()["check"], facts_text(facts)
    problems = []

    def flag(name: str, detail: str) -> None:
        problems.append({"check": name, "detail": detail})

    source_numbers = {int(run) for run in DIGIT_RUN.findall(source)}
    for number in sorted({run for run in DIGIT_RUN.findall(text) if int(run) not in source_numbers}):
        flag("number_not_in_facts", f"{number} is not in the facts (numbers and dates must come from the user)")
    people = " ".join(facts.get("named_people", [])) + " " + source
    for handle in HANDLE_PATTERN.findall(text):
        if handle not in people:
            flag("person_not_named", f"{handle} was not named by the user")
    for name in re.findall(rules["name_suffix_pattern"], text):
        if name not in people:
            flag("person_not_named", f"{name}님 was not named by the user")
    for link in URL_PATTERN.findall(text):
        if link.rstrip(".,)") not in source:
            flag("link_not_in_facts", f"{link} is not the user's link")
    length = len(text.strip())
    if not rules["min_characters"][language] <= length <= rules["max_characters"][language]:
        flag("length", f"{length} characters; between {rules['min_characters'][language]} and {rules['max_characters'][language]}")
    if len(_first_line(text)) > rules["max_first_line_characters"]:
        flag("first_line_long", "the first line is what LinkedIn shows before 'see more'; keep it short")
    if any(re.match(rules["form_label_pattern"], line) for line in text.split("\n")):
        flag("reads_like_a_form", "lines that start with 'label: value' read like a form; write sentences")
    if len(EMOJI_PATTERN.findall(text)) > rules["max_emoji"]:
        flag("too_many_emoji", f"at most {rules['max_emoji']}")
    for word in rules["boasting_words"][language]:
        if word in text.lower():
            flag("boasting_word", word)
    # 말하지 않은 연결어(원인·시간 순서)와 행동 유도 문구: 사실에 없으면 지어낸 것
    for word in rules["filler_words"]:
        if word in text and word not in source:
            flag("filler_not_given", f"'{word}' adds a nuance the user did not say; remove it, never pad")
    for word in rules["call_to_action_words"]:
        if word in text and word not in source:
            flag("call_to_action_not_given", f"'{word}': do not invite or ask readers unless the user said so")
    # 사람이 쓴 글처럼 읽히는지 (natural_rules.json): 본인이 준 배운 점·감사는 통과
    problems += natural.check(text, f"{source}\n{said}", "post", {group for group, key in (("lesson", "learned"), ("thanks", "thanks")) if key in facts} | ({"wish"} if is_wish_public else set()))
    problems += natural.unconsented_numbers(text, inside_numbers, is_numbers_public)
    ad = adcheck.check_text(text)
    if ad["is_ad_like"]:
        flag("sounds_like_an_ad", ", ".join(hit["rule"] for hit in ad["hits"]))
    # 짧아도 사실이면 허용: 문제가 아니라 알림으로만 남김 (채워 넣지 않음)
    notes = ["short_but_true: a short true post is fine; never pad it, offer 'later' to wait for one more real fact"] if length < rules["short_note_below"][language] else []
    notes += natural.hints(text, f"{source}\n{said}", "post")
    # 접속어는 참고만: 말하지 않은 인과인지 사람이 판단
    notes += [f"link_word_not_given '{word}': keep it only if the person said this cause or order"
              for word in rules["connector_words"] if word in text and word not in source]
    return {"ok": not problems, "code": "ok" if not problems else "brag_text_needs_changes", "problems": problems, "notes": notes, "ad_check": ad,
            "summary": "post matches the facts and the writing rules" if not problems else f"{len(problems)} problem(s): " + ", ".join(sorted({p['check'] for p in problems})),
            "next": None if not problems else "fix the text (never add facts the user did not give), then check again"}


def brag_command(args) -> dict:
    """brag plan|check|card|preview: facts in; plan, check result, card PNG or one Korean preview page out"""
    raw = read_input(args.input)
    try:
        data = json.loads(raw)
    except ValueError as error:
        return {"ok": False, "code": "bad_input", "error": f"input is not valid JSON: {error}",
                "next": "write the JSON to a file (a quoted heredoc keeps line breaks) and run again with --input FILE"}
    if args.action == "card":
        from linkedin_ops import brag_card
        if not isinstance(data.get("card"), dict):
            return {"ok": False, "code": "bad_input", "error": "no card in the input", "next": 'give {"card": {"chip", "headline", ...}}; `brag plan` returns one'}
        return brag_card.render_card(data["card"], args.out)
    if args.action == "plan":
        result = build_plan(data)
    elif args.action == "check":
        result = check_text(data.get("text", ""), clean_facts(data.get("facts", {})), data.get("language", "ko"), str(data.get("said", "")), data.get("is_wish_public") is True,
                            data.get("inside_numbers"), data.get("is_numbers_public") is True)
    else:
        from linkedin_ops import brag_preview
        result = brag_preview.build_preview(data, args.out)
    warnings = fact_warnings(data.get("facts", {}))
    return {**result, "warnings": warnings} if warnings else result

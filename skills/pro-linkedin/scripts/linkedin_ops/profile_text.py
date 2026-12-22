"""Headline and About: `plan` gives facts, limits and structure for the level; `check` tests the two variants the agent wrote
Python never writes the text and never adds a fact; it tests numbers, titles, limits, the first sentence, ads"""
import json
import re
from pathlib import Path

from linkedin_ops import adcheck, brag, natural, profile_check

RULES_PATH = Path(__file__).with_name("profile_text_rules.json")
SENTENCE_END = re.compile(r"[.!?。]|\n")
WORD = re.compile(r"\w+")
LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9+#.]*")
HANGUL = re.compile(r"[가-힣]")
PUNCTUATION = re.compile(r"[\s.,!?·|:;\-—'\"]+")


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def clean_facts(raw_facts: dict, rules: dict) -> dict:
    """Only known keys; skills and proof as lists of text"""
    facts = {}
    for key in rules["fact_keys"]:
        value = raw_facts.get(key)
        if isinstance(value, list):
            items = [str(item).strip() for item in value if str(item).strip()]
            if items:
                facts[key] = items
        elif value is not None and str(value).strip():
            facts[key] = str(value).strip()
    return facts


def _facts_text(facts: dict) -> str:
    return " ".join(" ".join(value) if isinstance(value, list) else value for value in facts.values())


def build_plan(plan_input: dict) -> dict:
    """facts + level > limits, structure, angles, questions for what is missing; no text"""
    rules, level_rules = load_rules(), profile_check.load_rules()
    language = plan_input.get("language", "ko")
    facts = clean_facts(plan_input.get("facts", {}), rules)
    level = plan_input.get("level")
    if level not in level_rules["levels"]:
        return {"ok": False, "code": "level_needed", "summary": "level must be beginner, junior or senior (ask the user to confirm it)",
                "next": "run `profile check` or ask the user which level fits"}
    missing = [key for key in ("role",) if key not in facts]
    if missing:
        return {"ok": False, "code": "facts_missing", "summary": "missing: " + ", ".join(missing), "missing": missing,
                "next": "ask the user, then plan again"}
    # 근거가 비면 수준별 질문으로 먼저 끌어낸다 (숫자 지어내기 금지)
    questions = level_rules["levels"][level]["questions"][language] if "proof" not in facts else []
    return {"ok": True, "code": "ok", "level": level, "language": language, "facts": facts, "limits": rules["limits"],
            "structure": rules["structure"][level], "angles": {k: v[language] for k, v in rules["angles"].items()},
            "variant_count": rules["variant_count"], "ask_first": questions,
            "summary": f"{level}: facts checked, write {rules['variant_count']} variants of the headline and of the About",
            "next": "write the variants in the user's voice (SKILL.md, Writing headline and About), run `profile text-check`"}


def _latin_words(text: str) -> dict:
    """lower-case > as written; a sentence-ending dot is not part of the word"""
    return {word.rstrip(".").lower(): word.rstrip(".") for word in LATIN_WORD.findall(text)}


def _names_not_given(text: str, source: str, tool_words: list) -> list[str]:
    """Tool and product names the user never gave. Korean text: every Latin word; English text: known tool names"""
    words, known = _latin_words(text), _latin_words(source)
    is_korean = bool(HANGUL.search(text))
    return [written for word, written in words.items()
            if len(word) > 1 and word not in known and (is_korean or word in tool_words)]


def _first_sentence(text: str) -> str:
    return SENTENCE_END.split(text.strip(), 1)[0]


def _check_one(kind: str, text: str, level: str, facts: dict, banner_text: str, rules: dict, level_rules: dict, said: str = "", is_wish_public: bool = False,
               inside_numbers: list | None = None, is_numbers_public: bool = False) -> list[dict]:
    limits, problems = rules["limits"], []
    source = _facts_text(facts)

    def flag(name: str, detail: str) -> None:
        problems.append({"check": name, "detail": detail})

    length = len(text.strip())
    if kind == "headline":
        low, high = limits["headline_min_characters"], limits["headline_max_characters"]
    else:
        low, high = limits["about_min_characters"], min(limits["about_max_characters"][level], limits["about_hard_max_characters"])
    if not low <= length <= high:
        flag("length", f"{length} characters; between {low} and {high}")
    known_numbers = {int(run) for run in brag.DIGIT_RUN.findall(source)}
    for run in sorted({run for run in brag.DIGIT_RUN.findall(text) if int(run) not in known_numbers}):
        flag("number_not_in_facts", f"{run} is not in the facts")
    lowered, known = text.lower(), source.lower()
    for word in rules["title_words"]:
        if word in lowered and word not in known:
            flag("title_not_in_facts", f"'{word}' is a title the user did not give")
    for word in brag.load_types()["check"]["boasting_words"]["ko"] + brag.load_types()["check"]["boasting_words"]["en"]:
        if word in lowered:
            flag("boasting_word", word)
    for name in _names_not_given(text, f"{source}\n{said}", rules["tool_words"]):
        flag("name_not_in_facts", f"'{name}' is not in the facts or the user's words")
    for opener in level_rules["weak_about_openers"]:
        if kind == "about" and lowered.startswith(opener):
            flag("weak_opener", opener)
    if kind == "about" and len(_first_sentence(text)) > limits["about_first_sentence_max_characters"]:
        flag("first_sentence_long", "the first lines are all that shows before 'see more'; put the point in a short first sentence")
    if kind == "headline" and sum(mark in text for mark in rules["headline_separators"]) > 1:
        flag("mixed_separators", "one kind of separator at most; write it as a phrase")
    if kind == "headline" and banner_text and PUNCTUATION.sub("", banner_text) in PUNCTUATION.sub("", text):
        flag("banner_repeats_headline", "the banner line must not repeat the headline word for word")
    problems += natural.check(text, f"{source}\n{said}", kind, {"wish"} if is_wish_public else set())
    problems += natural.unconsented_numbers(text, inside_numbers, is_numbers_public)
    if adcheck.check_text(text)["is_ad_like"]:
        flag("sounds_like_an_ad", "reads like an ad")
    return problems


def check_variants(check_input: dict) -> dict:
    """1 or 2 variants of one kind (headline or about): each tested, and they must differ"""
    rules, level_rules = load_rules(), profile_check.load_rules()
    kind, level = check_input.get("kind"), check_input.get("level")
    if kind not in ("headline", "about") or level not in level_rules["levels"]:
        return {"ok": False, "code": "bad_input", "summary": "kind must be headline or about; level beginner, junior or senior"}
    facts = clean_facts(check_input.get("facts", {}), rules)
    variants = [str(text).strip() for text in check_input.get("variants", [])]
    results = [{"index": i + 1, "text": text, "problems": _check_one(kind, text, level, facts, check_input.get("banner_text", ""), rules, level_rules, str(check_input.get("said", "")), check_input.get("is_wish_public") is True,
                                        check_input.get("inside_numbers"), check_input.get("is_numbers_public") is True),
                "hints": natural.hints(text, str(check_input.get("said", "")), kind)}
               for i, text in enumerate(variants)]
    whole = []
    # 근거가 하나면 안도 하나: 자리를 채우지 않음
    if not 1 <= len(variants) <= rules["variant_count"]:
        whole.append({"check": "variant_count", "detail": f"{len(variants)} variants; 1 or {rules['variant_count']}"})
    if len({frozenset(WORD.findall(text.lower())) for text in variants}) < len(variants):
        whole.append({"check": "variants_too_alike", "detail": "same words in another order; the reader must learn something different"})
    failed = [r["index"] for r in results if r["problems"]]
    ok = not failed and not whole
    return {"ok": ok, "code": "ok" if ok else "profile_text_needs_changes", "variants": results, "problems": whole,
            "summary": f"{kind}: {len(variants)} variant(s) match the facts and the limits" if ok else f"{kind}: variants with problems: {failed or 'none'}; {len(whole)} set problem(s)",
            "next": None if ok else "fix the text (never add facts), check again"}

"""What the person reads and types: cards, opening, closing, answer words, sources of numbers"""
from __future__ import annotations

import re

from linkedin_ops import writing

NUMBER_PATTERN = re.compile(r"\d+(?:[.,]\d+)*")
BASIS_WORD = "근거"
MIDDLE_DOTS = set("\u00b7\u2022\u2027\u318d\u30fb")  # 새 글에 넣지 않는 가운뎃점 모양
SHORT_TEXT_CHARACTERS = 40


def ordered_numbers(text: str) -> list[str]:
    return list(dict.fromkeys(NUMBER_PATTERN.findall(text)))


def numbers(text: str) -> set[str]:
    return set(ordered_numbers(text))


def options_of(item: dict, decision: dict) -> list[str]:
    if "options" in decision:
        return decision["options"]
    return [item["after"]] if item["after"] else []


def are_alike(first: str, second: str, rules: dict) -> bool:
    """낱말 묶음이 거의 같으면 같은 글 (순서만 바꾼 것)"""
    words = [{re.sub(r"(?<=.)[을를은는이가의]$", "", w) for w in re.findall(r"\w+", text.lower())} for text in (first, second)]
    union = words[0] | words[1]
    return not union or len(words[0] & words[1]) / len(union) >= rules["alike_versions_share"]


def is_basis_request(typed: str) -> bool:
    return BASIS_WORD in typed or typed.strip().lower() == "why"


def _public_numbers(item: dict) -> set[str]:
    """이미 공개된 것(프로필, 공개 README)에 있는 숫자"""
    return numbers(" ".join([item["before"], *(row["value"] for row in item["facts"])]))


def unsourced_numbers(item: dict, text: str, said: list[str]) -> set[str]:
    return numbers(text) - _public_numbers(item) - numbers(" ".join(said))


def private_numbers(item: dict, options: list[str], decision: dict) -> list[str]:
    """본인 말이나 비공개 자료에서만 나온 숫자: 보여 주기 전에 물음"""
    private = numbers(" ".join(decision.get("said", []))) - _public_numbers(item) - set(decision.get("public", []))
    return [n for n in ordered_numbers(" ".join(options)) if n in private]


def _quoted_phrase(options: list[str], asked: list[str]) -> str:
    """물어볼 숫자가 들어 있는 말 토막 (예: 월 30건에서 0건)"""
    end = r"(?=(?:으로|로|을|를|이|가|은|는)?(?:\s|[.,]|$))"
    span = r"(?:[월연주]\s?)?" + re.escape(asked[0]) + (r".*?" + re.escape(asked[-1]) if len(asked) > 1 else "") + r"[^\s\d]*?" + end
    found = next((match.group() for text in options if (match := re.search(span, text))), ", ".join(asked))
    return found


def _topic(phrase: str, language: str) -> str:
    """'...'은/는: 끝 글자 받침으로 고름; 한글이 아니면 쉼표"""
    last = phrase[-1]
    if language != "ko" or not "가" <= last <= "힣":
        return f"'{phrase}',"
    return f"'{phrase}'" + ("은" if (ord(last) - ord("가")) % 28 else "는")


def read_answer(item: dict, typed: str, rules: dict, is_number_question: bool = False) -> tuple[str | None, int | None]:
    """Typed words (네 2, 고칠래, 안 할래, 빼, 내가 받았어, 밝혀도 돼) > (answer, picked version)"""
    table = "number_answers" if is_number_question else {"remove": "remove_answers", "award": "award_answers"}.get(item["kind"], "answers")
    number = re.search(r"\d", typed)
    word = re.sub(r"[\d번.\s!]", "", typed).lower()
    return next((answer for answer, said in rules[table].items() if word in said), None), int(number.group()) if number else None


def _source_name(source: str, rules: dict, language: str) -> str:
    if source.startswith("README of "):
        return source.split("/")[-1] + " README"
    if source.startswith("GitHub ") and "/" in source:
        return "GitHub " + source.split("/")[-1]
    return rules["sources"][language].get(source, source)


def basis(item: dict, decision: dict, rules: dict, language: str) -> list[str]:
    """새 글의 숫자가 어디서 왔는지, 그리고 글쓴이가 적은 근거"""
    options = options_of(item, decision)
    shown = [n for n in ordered_numbers(" ".join(options)) if n not in numbers(item["before"])]
    found: dict[str, list[str]] = {}  # 근거 한 줄 > 그 줄로 확인되는 숫자들
    for number in shown:
        row = next((row for row in item["facts"] if number in numbers(row["value"])), None)
        if row:
            said = f"{_source_name(row['source'], rules, language)}, \"{row['value'][:SHORT_TEXT_CHARACTERS * 2]}\""
            found.setdefault(said, []).append(number)
    say = rules["say"][language]["source"]
    lines = [f"{', '.join(used)} = {said}" for said, used in found.items()]
    return [say.format(source=line) for line in [*lines, *decision.get("sources", [])]]


def _remarks(options: list[str], rules: dict, language: str) -> list[str]:
    """사람이 고친 글은 다시 쓰지 않고, 걸리는 점만 한 줄"""
    found = [flag for text in options for flag in writing.check(text, [])][:1]
    say = rules["say"][language]
    return [say.get(flag["rule"], say["other"]).format(found=flag["found"]) for flag in found]


def card(item: dict, decision: dict, rules: dict, language: str) -> dict:
    """휴대폰 한 화면 분량: 무엇, 왜, 지금 글, 새 글, 근거, 고를 말"""
    options, say = options_of(item, decision), rules["say"][language]
    asked = private_numbers(item, options, decision)
    is_changed = decision.get("answer") == "change"
    if asked:
        shape = "number"
    elif len(options) > 1:
        shape = "pick"
    elif item["kind"] in ("remove", "award"):
        shape = item["kind"]
    else:
        shape = "question" if item["kind"] == "question" and not options else "text"
    shown = {"id": item["id"], "what": item["what"], "why": say["changed"] if is_changed else item["why"], "now": item["before"],
             "new": options if len(options) > 1 else (options[0] if options else ""),
             "basis": [] if asked else basis(item, decision, rules, language), "answer_with": rules["answer_with"][language][shape],
             "remarks": _remarks(options, rules, language) if is_changed else []}
    if asked:  # 숫자부터 확인, 새 글은 아직 보여 주지 않음
        shown.update(why=say["number"].format(phrase=_topic(_quoted_phrase(options, asked), language)), new="")
    return shown


def left_out_sentence(names: list[str], rules: dict, language: str) -> str:
    return rules["left_out"][language].format(names=", ".join(names)) if names else ""


def opening(sections: dict, open_items: list[dict], rules: dict, language: str) -> str:
    """무엇을 읽었고 어디부터 볼지 두 줄"""
    say, areas = rules["say"][language], rules["areas"][language]
    lines = []
    if sections:
        unread = [areas.get(name, name) for name, state in sections.items() if state == "not_read"]
        lines.append(say["read"].format(count=len(sections) - len(unread) + 1))  # +1: 첫 화면
        lines += [say["unread"].format(names=", ".join(unread))] if unread else []
    if open_items:
        lines.append(say["first"].format(area=areas[open_items[0]["section"]], total=len(open_items)))
    return "\n".join(lines)


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= SHORT_TEXT_CHARACTERS else text[:SHORT_TEXT_CHARACTERS] + "…"


def closing(chosen: list[dict], items: dict, left: int, rules: dict, language: str) -> str:
    """고른 것 지금 > 새 글, 남은 개수, 질문 하나"""
    say = rules["say"][language]
    if not chosen:
        return say["none"]
    lines = [say["chosen"]]
    for row in chosen:
        what = items[row["id"]]["what"]
        if row["op"] == "remove":
            lines.append(f"{what}: {say['removed']} {_short(row['before'])}")
        else:
            before = _short(row["before"]) if row["before"] else say["added"]
            lines.append(f"{what}: {before} > {_short(row['after'])}")
    return "\n".join([*lines, "", say["more"].format(left=left) if left else say["only"]])

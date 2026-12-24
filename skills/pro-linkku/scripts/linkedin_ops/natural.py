"""Does a text read as written by a person? one rule file (natural_rules.json) for every text check
Words the person wrote themselves (`said`) always pass"""
import datetime
import json
import re
import statistics
from pathlib import Path

RULES_PATH = Path(__file__).with_name("natural_rules.json")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
SENTENCE = re.compile(r"[^.!?。\n]+[.!?。]*")
WORD = re.compile(r"[가-힣A-Za-z0-9]+")
HASHTAG = re.compile(r"(?<![\w&])#[\w가-힣]+")
# 사람도 모델만큼 쓰는 표현은 거절하지 않고 알림만 주는 종류 (#276)
PEOPLE_WRITE_FREELY = ("post", "comment")
TWO_UI_HINT = "keep one '의' or use a verb"
SAME_ENDING_HINT = "three sentences in a row end alike and are as long"
LINK_OR_HASHTAG = re.compile(r"https?://\S+|#\S+")
TRAILING_LINE = re.compile(r"^\s*(https?://\S+|(#\S+\s*)+)\s*$")


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def _problem(name: str, found: str, hint: str) -> dict:
    return {"check": name, "detail": f"'{found}': {hint}"}


def _pattern_problems(text: str, said: str, kind: str, allowed: set, rules: dict) -> list[dict]:
    problems = []
    for rule in rules["words"] + rules["translation_style"] + rules["patterns"]:
        if kind not in rule.get("kinds", [kind]) or rule.get("group") in allowed or kind in rule.get("hint_only_kinds", []):
            continue
        # 본인이 쓴 표현(같은 규칙에 걸리는 말)이 있으면 통과. 공개하면 곤란한 말은 예외 (허락 뒤 allowed 로만)
        if rule.get("is_only_against_said") and not said:  # 사용자 말이 없으면 좁혔는지 알 수 없음
            continue
        if not rule.get("is_checked_even_if_said") and re.search(rule["regex"], said):
            continue
        found = re.search(rule["regex"], text)
        if found:
            problems.append(_problem(rule["id"], found.group(0).strip(), rule["hint"]))
    return problems


def _symbol_problems(text: str, said: str, rules: dict) -> list[dict]:
    symbols = rules["symbols"]
    return [_problem("symbol", mark, symbols["hint"]) for mark in symbols["characters"] if mark in text and mark not in said]


def _two_ui(sentence: str, rules: dict) -> str:
    """한 구절(가까운 3어절) 안의 조사 '의' 2번 > 그 구절"""
    words = WORD.findall(sentence)
    marked = [i for i, word in enumerate(words)
              if len(word) > 1 and word.endswith("의") and not word.endswith(tuple(rules["words_ending_in_ui"]))]
    for first, second in zip(marked, marked[1:]):
        if second - first <= 2:
            return " ".join(words[first:second + 1])
    return ""


def _noun_chain(sentence: str, rules: dict) -> str:
    """조사 없이 이어진 추상 명사 4개 이상 > 그 구절"""
    chain = []
    nouns = set(rules["noun_chain"]["nouns"])
    for word in sentence.split():
        bare = word.strip(".,!?()'\"")
        is_noun = bare in nouns or any(bare.startswith(noun) and len(bare) - len(noun) <= 1 for noun in nouns)
        chain = [*chain, bare] if is_noun else []
        # 조사가 붙은 낱말에서 묶음이 끝남
        if len(chain) >= rules["noun_chain"]["length"]:
            return " ".join(chain)
        if is_noun and bare not in nouns:
            chain = []
    return ""


def _same_endings(sentences: list[str], said: str, rules: dict) -> str:
    """같은 어미 + 비슷한 길이의 문장 3개 연속 > 그 어미"""
    limit, run = rules["same_ending"], []
    for sentence in sentences:
        bare = sentence.strip().rstrip(".!?。 ")
        if not bare or bare in said or not re.search("[가-힣]$", bare):
            run = []
            continue
        ending = bare[-limit["ending_characters"]:]
        run = [*run, bare] if run and run[-1].endswith(ending) else [bare]
        lengths = [len(item) for item in run[-limit["count"]:]]
        if len(run) >= limit["count"] and max(lengths) - min(lengths) <= max(limit["length_slack"], limit["length_slack_ratio"] * max(lengths)):
            return ending
    return ""


def _mixed_endings(sentences: list[str], said: str, rules: dict) -> str:
    """~합니다 와 ~해요 가 섞임 (본인이 섞어 쓰면 통과) > 섞인 두 어미"""
    rule = rules["mixed_endings"]
    found = {}
    for name in ("formal", "polite"):
        hits = [s.rstrip(".!?。 ") for s in sentences if re.search(rule[name], s.rstrip(".!?。 ")) and s.rstrip(".!?。 ") not in said]
        if not hits:
            return ""
        found[name] = hits[0][-4:]
    said_endings = [s.strip().rstrip(".!?。 ") for s in SENTENCE.findall(said)]
    is_own_habit = all(any(re.search(rule[name], s) for s in said_endings) for name in ("formal", "polite"))
    return "" if is_own_habit else f"{found['formal']} / {found['polite']}"


def machine_signs(text: str, said: str = "", kind: str = "post", rules: dict | None = None) -> list[dict]:
    """긴 한국어 글에서 요즘 모델이 쓴 티 > [{id, hint}] (짧은 글, 본인이 쓴 글 그대로면 빈 목록)"""
    rule = (rules or load_rules())["machine_signs"]
    prose = LINK_OR_HASHTAG.sub("", text)
    sentences = [s.strip() for s in SENTENCE.findall(prose) if len(re.findall("[가-힣]", s)) > 3]
    if kind not in rule["kinds"] or len(sentences) < rule["min_sentences"] or text.strip() in said:
        return []
    lengths, word_count = [len(s) for s in sentences], len(WORD.findall(prose))
    phrase_count = sum(bool(re.search(phrase, prose)) for phrase in rule["phrases"] if phrase != "_note")
    paragraphs = [count for block in re.split(r"\n\s*\n", prose)
                  if (count := sum(len(re.findall("[가-힣]", s)) > 3 for s in SENTENCE.findall(block)))]

    def has_sign(sign: dict) -> bool:
        if "long_characters" in sign:
            return sum(n >= sign["long_characters"] for n in lengths) < sign["min_long_sentences"] and max(lengths) < sign["or_one_of_characters"]
        if "max_length_variation" in sign:
            return statistics.pstdev(lengths) / statistics.mean(lengths) < sign["max_length_variation"]
        if "max_paragraph_variation" in sign:
            return len(paragraphs) > 2 and statistics.pstdev(paragraphs) < sign["max_paragraph_variation"]
        if "min_phrases" in sign:
            return phrase_count >= sign["min_phrases"]
        # 본인이 말한 표현과 숫자는 세지 않음
        found = sum(hit.group(0) not in said for hit in re.finditer(sign["regex"], prose)) if "max" not in sign else len(re.findall(sign["regex"], prose))
        if "min_per_100_words" in sign:
            return 100 * found / word_count >= sign["min_per_100_words"]
        return found <= sign["max"] if "max" in sign else found >= sign["min"]
    return [{"id": sign["id"], "hint": sign["hint"]} for sign in rule["signs"] if has_sign(sign)]


def _last_prose_line(text: str) -> str:
    """링크와 해시태그만 있는 줄을 뺀 마지막 줄"""
    lines = [line.strip() for line in text.splitlines() if line.strip() and not TRAILING_LINE.match(line)]
    return lines[-1] if lines else ""


def check(text: str, said: str = "", kind: str = "post", allowed: set | None = None) -> list[dict]:
    """text + the person's own words > problems [{check, detail}]; allowed: groups the person gave (lesson, thanks, feeling)"""
    rules = load_rules()
    problems = _symbol_problems(text, said, rules) + _pattern_problems(text, said, kind, allowed or set(), rules)
    sentences = [s.strip() for s in SENTENCE.findall(text) if s.strip()]
    two_ui = next((hit for s in sentences if (hit := _two_ui(s, rules)) and hit not in said), "")
    if two_ui and kind not in PEOPLE_WRITE_FREELY:
        problems.append(_problem("two_ui", two_ui, TWO_UI_HINT))
    last = _last_prose_line(text)
    if kind in rules["closing_question_kinds"] and last.endswith(("?", "？")) and last not in said:
        problems.append(_problem("closing_question", last[-20:], "end at the facts, without asking readers"))
    if len(HASHTAG.findall(text)) > rules["max_hashtags"]:
        problems.append(_problem("too_many_hashtags", str(len(HASHTAG.findall(text))), f"at most {rules['max_hashtags']}"))
    mixed = _mixed_endings(sentences, said, rules) if kind in rules["mixed_endings"]["kinds"] else ""
    if mixed:
        problems.append(_problem("mixed_endings", mixed, rules["mixed_endings"]["hint"]))
    signs = machine_signs(text, said, kind, rules)
    if len(signs) > rules["machine_signs"]["max_signs"]:
        problems.append({"check": "reads_like_ai", "detail": f"{len(signs)} signs of a machine text; read it aloud and write it again from the person's own words and facts "
                         "(references/korean-voice.md), never patch words in to pass: " + "; ".join(f"{sign['id']}: {sign['hint']}" for sign in signs)})
    return problems


def _repeated_ending(sentences: list[str], said: str, kind: str, rules: dict) -> str:
    return _same_endings(sentences, said, rules) if kind in rules["same_ending_kinds"] else ""


def hints(text: str, said: str = "", kind: str = "post") -> list[str]:
    """거절하지 않는 참고 사항: 같은 끝맺음 3문장, 명사 4개 연속"""
    rules = load_rules()
    sentences = [s.strip() for s in SENTENCE.findall(text) if s.strip()]
    notes = []
    ending = _repeated_ending(sentences, said, kind, rules)
    if ending:
        notes.append(f"same_ending '{ending}': {SAME_ENDING_HINT}; only if it still reads naturally, never twist a sentence")
    chain = next((hit for s in sentences if (hit := _noun_chain(s, rules)) and hit not in said), "")
    if chain:
        notes.append(f"noun_chain '{chain}': {rules['noun_chain']['hint']}")
    two_ui = next((hit for s in sentences if (hit := _two_ui(s, rules)) and hit not in said), "")
    if two_ui and kind in PEOPLE_WRITE_FREELY:
        notes.append(f"two_ui '{two_ui}': {TWO_UI_HINT}")
    for rule in rules["words"] + rules["translation_style"] + rules["patterns"]:
        found = re.search(rule["regex"], text) if kind in rule.get("hint_only_kinds", []) else None
        if found and not re.search(rule["regex"], said):
            notes.append(f"{rule['id']} '{found.group(0).strip()}': people write this too, fine once or twice")
    return notes + _machine_notes(text, said, kind, rules)


def wrong_particles(text: str, rules: dict | None = None) -> list[str]:
    """영어 이름 뒤 조사 <-> 한국어로 읽을 때의 받침 > ['API을 > API를']"""
    rule, wrong = (rules or load_rules())["particles"], []
    fits = {**{particle: True for particle in rule["pairs"]}, **{particle: False for particle in rule["pairs"].values()}}
    for name, particle in re.findall(r"([A-Za-z][A-Za-z/]*)(으로|[을를은는이가과와로])(?![가-힣])", text):
        word = name.split("/")[-1]
        if word in rule["words_with_final"] or word in rule["words_without_final"]:
            has_final, has_rieul = word in rule["words_with_final"], word in rule["words_with_rieul"]
        elif word.isupper():
            has_final, has_rieul = word[-1] in rule["letters_with_final"], word[-1] in rule["letters_with_rieul"]
        else:
            continue
        # ㄹ 받침 뒤에는 '로'
        needs_final = has_final and not (has_rieul and particle in ("로", "으로"))
        if fits[particle] != needs_final:
            other = rule["pairs"].get(particle) or next(key for key, value in rule["pairs"].items() if value == particle)
            wrong.append(f"{name}{particle} > {name}{other}")
    return list(dict.fromkeys(wrong))


def _short_run(text: str, rules: dict) -> str:
    """한 문단 안에서 짧은 문장이 이어짐 > 그 문장들 (목록 줄과 질문은 제외)"""
    rule = rules["short_run"]
    for block in re.split(r"\n\s*\n", text):
        run = []
        for sentence in (s.strip() for s in SENTENCE.findall(block)):
            is_short = not re.match(r"[^\w\"'“‘(]", sentence) and not sentence.endswith((",", "?")) and len(re.findall("[가-힣]", sentence)) > 3 and len(sentence) <= rule["max_characters"]
            run = [*run, sentence] if is_short else []
            if len(run) >= rule["count"]:
                return " ".join(run)
    return ""


def _machine_notes(text: str, said: str, kind: str, rules: dict) -> list[str]:
    """거절 기준에 못 미친 티, 클로드가 자주 쓰는 낱말, 기준이 오래됐는지"""
    rule = rules["machine_signs"]
    if kind not in rule["kinds"] or not re.search("[가-힣]", text):
        return []
    short_run = _short_run(text, rules)
    signs, word = machine_signs(text, said, kind, rules), re.search(rule["claude_words"]["regex"], text)
    notes = [f"machine_sign {sign['id']}: {sign['hint']}" for sign in signs] if len(signs) <= rule["max_signs"] else []
    notes += [f"particle '{pair}'" for pair in wrong_particles(text, rules)]
    if short_run and short_run not in said:
        notes.append(f"short_run '{short_run}': {rules['short_run']['hint']}")
    if word and word.group(0) not in said:
        notes.append(f"claude_word '{word.group(0)}': {rule['claude_words']['hint']}")
    age = (datetime.date.today() - datetime.date.fromisoformat(rule["checked_on"])).days
    if age > rule["refresh_after_days"]:
        notes.append(f"machine_signs_old: measured {age} days ago on {rule['models']}; newer models write differently, so trust the person's own posts more")
    return notes


def unconsented_numbers(text: str, inside_numbers: list, is_numbers_public: bool) -> list[dict]:
    """회사 안 숫자는 따로 "네"를 받기 전에는 글에 넣지 않음"""
    if is_numbers_public:
        return []
    shown = set(NUMBER.findall(text))
    return [_problem("inside_number", number, "ask first whether this company number may be public; show the version without it")
            for item in inside_numbers or [] for number in NUMBER.findall(str(item)) if number in shown]

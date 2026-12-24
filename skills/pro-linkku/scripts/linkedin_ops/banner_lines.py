"""Banner text lines: pick the break by meaning and refuse bad ones (a line ending on 안 or 못, a number cut from its unit)"""
import re

NUMBER_PATTERN = re.compile(r"^[\d.,]+$")


def _is_number_word(word: str, rules: dict) -> bool:
    return bool(NUMBER_PATTERN.match(word)) or word in rules["counting_numerals"]


def bad_breaks(lines: list[str], rules: dict) -> list[str]:
    """Problems of a given break: line ends on 안/못, number split from its unit"""
    rule, problems = rules["line_break"], []
    for before, after in zip(lines, lines[1:]):
        last_word, first_word = before.split()[-1], after.split()[0]
        if last_word in rule["never_end_line_with"]:
            problems.append(f"a line must not end on '{last_word}'")
        if first_word.startswith(tuple(rule["never_start_line_with_prefix"])):
            problems.append(f"a line must not start on '{first_word}'")
        if _is_number_word(last_word, rules["line_break"]) and any(first_word.startswith(unit) for unit in rule["units"]):
            problems.append(f"'{last_word} {first_word}' must stay on one line")
    return problems


def _score(lines: list[str], rule: dict) -> float:
    """Lower is better: balanced lengths, a break after a comma, no lone short word on the last line"""
    score = abs(len(lines[0]) - len(lines[1]))
    if lines[0].rstrip().endswith((",", "，")):
        score -= rule["punctuation_bonus"]
    if len(lines[1].split()) == 1 and len(lines[1]) <= rule["orphan_max_characters"]:
        score += rule["orphan_penalty"]
    return score


def choose_lines(text: str, rules: dict) -> list[str]:
    """text > 1 line (one word) or 2 lines at the best allowed break; none allowed > one line"""
    words = text.split()
    if len(words) < 2:
        return [text.strip()]
    options = [[" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))]
    allowed = [lines for lines in options if not bad_breaks(lines, rules)]
    return min(allowed, key=lambda lines: _score(lines, rules["line_break"])) if allowed else [text.strip()]

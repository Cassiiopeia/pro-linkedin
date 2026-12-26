"""Every number that protects the account, in one table: default, allowed range, which direction loosens it
config.json `limits` holds the chosen values; a new limit is one row here"""
from __future__ import annotations

import datetime
import time
from dataclasses import dataclass

from linkedin_ops.settings_table import Words

SECTION = "limits"
# a single number N for a range limit means N to N+5 seconds
RANGE_SPREAD = 5
UNTIL_FORMAT = "%Y-%m-%dT%H:%M"


@dataclass(frozen=True)
class Limit:
    name: str
    default: int
    lowest: int
    highest: int
    looser: str  # "higher" or "lower": the direction that loosens the protection
    description: str
    label_ko: str
    words: Words
    is_range: bool = False
    is_yes_needed: bool = True
    applies_to: str = "all"  # posts, comments, profile, reads: one shared value for now


TABLE = {limit.name: limit for limit in (
    Limit("min_gap_seconds", 120, 25, 3600, "lower", "seconds between two changes (25, or a range such as 25-40)",
          "변경 사이 간격(초)",
          Words(50, "더 천천히 해", "Take it slower", ko_title="작업 사이 간격", en_title="Time between changes"), is_range=True),
    Limit("daily_limit", 10, 1, 100, "higher", "changes in 24 hours", "하루에 바꿀 수 있는 횟수",
          Words(130, "하루에 다섯 번만 바꿔", "Change things five times a day", is_on_site=False)),
    Limit("daily_page_loads", 150, 20, 600, "higher", "page loads in 24 hours", "하루에 여는 페이지 수",
          Words(140, "오늘은 페이지를 100번만 열어", "Open at most 100 pages a day", is_on_site=False)),
    Limit("changes_per_yes", 5, 1, 5, "higher", "extra changes one yes can open", "한 번 허락에 더 바꾸는 횟수",
          Words(150, "허락하면 두 번만 더 해", "Two more changes when I say yes", is_on_site=False)),
    Limit("pages_per_yes", 50, 1, 50, "higher", "extra page loads one yes can open", "한 번 허락에 더 여는 페이지 수",
          Words(160, "허락하면 20페이지만 더 봐", "Twenty more pages when I say yes", is_on_site=False)),
    Limit("yes_valid_minutes", 60, 1, 60, "higher", "minutes an extra allowance lasts", "허락이 유지되는 시간(분)",
          Words(170, "허락은 30분만 유지해", "My yes lasts 30 minutes", is_on_site=False)),
    Limit("read_rows_per_run", 100, 1, 100, "higher", "rows one read returns at most", "한 번에 읽는 줄 수",
          Words(180, "한 번에 50줄만 읽어", "Read 50 rows at a time", is_on_site=False)),
    Limit("view_rounds_per_run", 20, 1, 20, "higher", "scroll rounds of one view at most", "한 번에 화면을 내리는 횟수",
          Words(190, "화면은 다섯 번만 내려", "Scroll five times at most", is_on_site=False)),
    Limit("profile_read_loads", 12, 4, 12, "higher", "page load budget of one profile read", "프로필 읽기 한 번의 페이지 수",
          Words(200, "프로필은 8페이지 안에서 읽어", "Read my profile within 8 pages", is_on_site=False)),
)}


def _is_whole(number) -> bool:
    return isinstance(number, int) and not isinstance(number, bool)


def normalize(limit: Limit, raw):
    """Stored or typed value > int, or [low, high] for a range limit; ValueError says what is wrong"""
    wanted = f"a whole number from {limit.lowest} to {limit.highest}"
    if limit.is_range:
        wanted += " (or a range such as 25-40)"
    if isinstance(raw, str):
        parts = raw.strip().split("-")
        if not all(part.strip().isdigit() for part in parts) or len(parts) > (2 if limit.is_range else 1):
            raise ValueError(f"must be {wanted} (found {raw!r})")
        raw = [int(part) for part in parts] if len(parts) == 2 else int(parts[0])
    numbers = raw if limit.is_range and isinstance(raw, list) and len(raw) == 2 else [raw]
    if not all(_is_whole(number) and limit.lowest <= number <= limit.highest for number in numbers) or numbers != sorted(numbers):
        raise ValueError(f"must be {wanted} (found {raw!r})")
    return list(raw) if isinstance(raw, list) else raw


def bounds(limit: Limit, value) -> tuple[int, int]:
    """Range limit value > (shortest, longest)"""
    if isinstance(value, list):
        return value[0], value[1]
    return value, min(value + RANGE_SPREAD, limit.highest)


def number(limit: Limit, value) -> int:
    """The one number that protects: the lower end of a range"""
    return value[0] if isinstance(value, list) else value


def is_looser(name: str, before, after) -> bool:
    limit = TABLE[name]
    if limit.looser == "lower":
        return number(limit, after) < number(limit, before)
    return number(limit, after) > number(limit, before)


def parse_until(raw: str, now: float | None = None) -> str:
    """today, YYYY-MM-DD (end of that day) or YYYY-MM-DD HH:MM > local time text; must be in the future"""
    now = time.time() if now is None else now
    text = raw.strip().replace("T", " ")
    try:
        if text == "today" or len(text) == 10:
            day = datetime.date.fromtimestamp(now) if text == "today" else datetime.date.fromisoformat(text)
            moment = datetime.datetime.combine(day + datetime.timedelta(days=1), datetime.time())
        else:
            moment = datetime.datetime.strptime(text, "%Y-%m-%d %H:%M")
    except ValueError:
        raise ValueError(f"until takes today, YYYY-MM-DD or YYYY-MM-DD HH:MM (found {raw!r})") from None
    if moment.timestamp() <= now:
        raise ValueError(f"until is already past (found {raw!r})")
    return moment.strftime(UNTIL_FORMAT)


def stored(data: dict, name: str):
    """What config.json holds for one limit: the `limits` entry, else the older top-level key"""
    section = data.get(SECTION)
    if isinstance(section, dict) and name in section:
        return section[name]
    return data.get(name)


def permanent(entry):
    """Value of a stored entry once any period has ended (None: the default)"""
    if isinstance(entry, dict):
        return entry.get("before") if "until" in entry else entry.get("value")
    return entry


def _line_of(text: str, name: str) -> str:
    """'line N' of the entry inside the file the user may have edited"""
    lines = text.splitlines()
    start = next((index for index, line in enumerate(lines) if f'"{SECTION}"' in line), 0)
    for index in [*range(start, len(lines)), *range(start)]:
        if f'"{name}"' in lines[index]:
            return f"line {index + 1}"
    return "unknown line"


def read(data: dict, text: str = "", now: float | None = None) -> tuple[dict, list[str]]:
    """config > {name: {"value", "until", "before"}} and what is wrong in the file (the default is used there)"""
    now = time.time() if now is None else now
    states, problems = {}, []
    section = data.get(SECTION)
    if section is not None and not isinstance(section, dict):
        problems.append(f"config.json {_line_of(text, SECTION)}: {SECTION} must be an object; every limit is at its default")
    for name in section if isinstance(section, dict) else []:
        if name not in TABLE and not name.startswith("_"):
            problems.append(f"config.json {_line_of(text, name)}: {SECTION}.{name} is not a limit; known: {', '.join(TABLE)}")

    def checked(limit: Limit, raw):
        if raw is None:
            return limit.default
        try:
            return normalize(limit, raw)
        except ValueError as error:
            problems.append(f"config.json {_line_of(text, limit.name)}: {limit.name} {error}; using {limit.default}")
            return limit.default

    for name, limit in TABLE.items():
        entry, until, before = stored(data, name), None, None
        if isinstance(entry, dict):
            before = checked(limit, entry.get("before"))
            raw = entry.get("value")
            if "until" in entry:
                try:
                    ends = datetime.datetime.strptime(str(entry["until"]).replace(" ", "T"), UNTIL_FORMAT).timestamp()
                except ValueError:
                    problems.append(f"config.json {_line_of(text, name)}: {name}.until must look like 2026-12-26T00:00; the period is ignored")
                    ends = 0
                if ends > now:
                    until = entry["until"]
                else:
                    raw = entry.get("before")
        else:
            raw = entry
        states[name] = {"value": checked(limit, raw), "until": until, "before": before if until else None}
    return states, problems

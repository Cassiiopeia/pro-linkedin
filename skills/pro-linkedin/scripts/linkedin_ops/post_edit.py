"""Edit a published post: the text it shows now + the wanted change > values of the `post-edit` draft"""
from __future__ import annotations

import difflib
import re

from linkedin_ops import own_voice

QUOTE_CHARACTERS = 60


def with_current_text(values: dict) -> tuple[dict, str | None]:
    """{activity, text} or {activity, replace: [{old, new}]} > (values, 문제)"""
    values = dict(values)
    replacements = values.pop("replace", None)
    found = re.search(r"(\d{10,})", str(values.get("activity", "")))
    if not found:
        return values, "activity must be the post's number or address (see `read posts`)"
    if (replacements is None) == ("text" not in values):
        return values, "give either text (the whole new text) or replace: [{old, new}]"
    if replacements is not None and not (isinstance(replacements, list) and replacements
                                         and all(isinstance(item, dict) and set(item) == {"old", "new"} for item in replacements)):
        return values, "replace must be a list of {old, new}"
    before = values.get("before") or own_voice.full_text(found.group(1))
    if not before:
        return values, "the post is not public: read it with `view post --url NUMBER` and give its whole text as before"
    text = values.get("text") or before
    for item in replacements or []:
        if text.count(item["old"]) != 1:
            return values, f"old must be in the post exactly once: {item['old'][:40]!r} is there {text.count(item['old'])} times"
        text = text.replace(item["old"], item["new"])
    if text.strip() == before.strip():
        return values, "the new text is the same as the present one"
    first_line = next(line.strip() for line in before.splitlines() if line.strip())
    return {"activity": found.group(1), "quote": first_line[:QUOTE_CHARACTERS].strip(), "before": before, "text": text}, None


def changes(before: str, text: str) -> str:
    """바뀐 문단만 (- 지금, + 바꿀 글)"""
    old, new = ([block.strip() for block in re.split(r"\n\s*\n", value) if block.strip()] for value in (before, text))
    lines = [line for line in difflib.ndiff(old, new) if line[:2] in ("- ", "+ ")]
    kept = sum(line.startswith("  ") for line in difflib.ndiff(old, new))
    return "\n\n".join(lines) + f"\n\n({kept} paragraphs stay as they are)"

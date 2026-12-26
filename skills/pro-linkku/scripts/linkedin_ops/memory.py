"""Writing memory: lessons from the user's own edits and feedback, kept on this computer.
Python stores and returns entries; the agent decides what to learn, what to forget and what to merge."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys

from linkedin_ops.input_text import read_input
from linkedin_ops import store

KINDS = ("feedback", "edit", "preference")
MAX_ENTRIES = 200
MAX_TEXT = 300
MAX_EDIT = 600
STALE_DAYS = 180
SIMILAR = 0.6


def _path():
    return store.work_folder() / "memory.json"


def entries() -> dict:
    data = store.read_json(_path(), {})
    return data if isinstance(data, dict) else {}


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _words(entry: dict) -> set:
    return set(re.findall(r"\w+", _normal(f"{entry['text']} {entry.get('before', '')} {entry.get('after', '')}")))


def _key(text: str) -> str:
    return hashlib.sha1(_normal(text).encode("utf-8")).hexdigest()[:8]


def _tags(raw) -> list[str]:
    items = raw if isinstance(raw, list) else str(raw or "").split(",")
    return sorted({str(tag).strip().lower() for tag in items if str(tag).strip()})


def learn(text: str, kind: str = "feedback", tags=None, before: str = "", after: str = "") -> dict:
    """One lesson in one line. The same lesson again is counted and keeps its id instead of becoming a second entry"""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        raise store.SettingError("memory learn needs --text: the lesson in one line, in the user's terms")
    if len(text) > MAX_TEXT:
        raise store.SettingError(f"keep the lesson under {MAX_TEXT} characters; it is {len(text)}")
    if kind not in KINDS:
        raise store.SettingError("kind must be one of " + ", ".join(KINDS))
    if kind == "edit" and not (before and after):
        raise store.SettingError("an edit needs --before and --after: only the sentence the user changed")
    if max(len(before or ""), len(after or "")) > MAX_EDIT:
        raise store.SettingError(f"keep --before and --after under {MAX_EDIT} characters each: only the changed part")
    saved, key, today = entries(), _key(text), dt.date.today().isoformat()
    if key not in saved and len(saved) >= MAX_ENTRIES:
        return {"ok": False, "code": "memory_full", "error": f"memory holds {len(saved)} entries, the most it keeps",
                "next": "memory tidy, then ask the user what to forget"}
    old = saved.get(key, {"count": 0, "created": today, "tags": []})
    entry = {**old, "id": key, "kind": kind, "text": text, "tags": _tags([*old["tags"], *_tags(tags)]),
             "count": old["count"] + 1, "updated": today}
    if before or after:
        entry.update(before=before.strip(), after=after.strip())
    saved[key] = entry
    store.write_json(_path(), saved)
    return {"entry": entry, "is_new": old["count"] == 0, "total": len(saved)}


def recall(tags=None, query: str = "", kind: str = "", limit: int = 20) -> list[dict]:
    """Entries with any of the tags (untagged ones always apply) and every word of the query; most confirmed first"""
    wanted, words = set(_tags(tags)), set(re.findall(r"\w+", _normal(query)))
    rows = [entry for entry in entries().values()
            if (not wanted or not entry["tags"] or wanted & set(entry["tags"]))
            and (not kind or entry["kind"] == kind) and words <= _words(entry)]
    rows.sort(key=lambda entry: (entry["count"], entry["updated"]), reverse=True)
    return rows[:max(1, min(limit, MAX_ENTRIES))]


def forget(entry_id: str) -> dict:
    saved = entries()
    if entry_id not in saved:
        raise store.SettingError(f"no memory entry {entry_id!r}; see memory recall")
    removed = saved.pop(entry_id)
    store.write_json(_path(), saved)
    return removed


def tidy() -> dict:
    """Lists lessons that say nearly the same thing and one-time lessons not confirmed for half a year.
    Nothing is removed here: the agent asks the user, then forgets by id"""
    rows = sorted(entries().values(), key=lambda entry: entry["created"])
    similar = []
    for number, one in enumerate(rows):
        for other in rows[number + 1:]:
            a, b = _words(one), _words(other)
            if a and b and len(a & b) / len(a | b) >= SIMILAR:
                similar.append({"ids": [one["id"], other["id"]], "texts": [one["text"], other["text"]]})
    cutoff = (dt.date.today() - dt.timedelta(days=STALE_DAYS)).isoformat()
    stale = [{"id": e["id"], "text": e["text"], "updated": e["updated"]}
             for e in rows if e["count"] == 1 and e["updated"] < cutoff]
    return {"similar": similar, "stale": stale, "total": len(rows),
            "summary": f"{len(similar)} similar pair(s), {len(stale)} stale of {len(rows)} entries",
            "next": "ask the user which to keep, then memory forget --id <id>" if similar or stale else None}


def command(args) -> dict:
    if args.action == "learn":
        fields = json.loads(read_input(args.input)) if args.input == "-" else {
            "text": args.text, "kind": args.kind, "tags": args.tags, "before": args.before, "after": args.after}
        if not isinstance(fields, dict):
            raise store.SettingError('--input - takes a JSON object {"text", "kind", "tags", "before", "after"}')
        return learn(fields.get("text") or "", fields.get("kind") or "feedback", fields.get("tags"),
                     fields.get("before") or "", fields.get("after") or "")
    if args.action == "forget":
        if not args.id:
            raise store.SettingError("memory forget needs --id (from memory recall)")
        return {"forgotten": forget(args.id), "total": len(entries())}
    if args.action == "tidy":
        return tidy()
    rows = recall(args.tags, args.query or "", args.kind or "", args.limit)
    total = len(entries())
    return {"entries": rows, "total": total, "summary": f"{len(rows)} of {total} entries",
            "next": "memory tidy" if total >= MAX_ENTRIES * 0.9 else None}

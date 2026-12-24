"""approved.json: the only list apply may write. Each item carries the hash of what the person said yes to
{format:1, account, profile_read, code, items:[{id, section, op, before, after, answer, yes_at, hash}]}
account = public profile id that was read; code = hash over the ordered item hashes (the one final yes)"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from linkedin_ops import confirm_code, store

FORMAT = 1
FILE_NAME = "approved.json"
OPERATIONS = ("add", "replace", "remove")
ANSWERS = ("yes", "change")  # change = 고친 글을 다시 보고 그 글에 yes
HASHED_FIELDS = ("section", "op", "before", "after")


def _digest(value) -> str:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def item_hash(account: str, item: dict) -> str:
    """What one yes covers: account, section, op, before, after"""
    return _digest({"account": account, **{name: item[name] for name in HASHED_FIELDS}})


def plan_code(hashes: list[str]) -> str:
    return confirm_code.code_of(hashes, is_compact=True)


def path() -> Path:
    return store.work_folder() / FILE_NAME


def write(account: str, profile_read: str, items: list[dict]) -> dict:
    """items: {id, section, op, before, after, answer, yes_at}; the hash is filled in here"""
    rows = [{**{k: item[k] for k in ("id", *HASHED_FIELDS, "answer", "yes_at")}, "hash": item_hash(account, item)} for item in items]
    data = {"format": FORMAT, "account": account, "profile_read": profile_read, "code": plan_code([r["hash"] for r in rows]), "items": rows}
    store.write_json(path(), data)
    return data


def problem(data: dict) -> str | None:
    """Why the record may not be applied; None = every item is what the person said yes to"""
    if data.get("format") != FORMAT:
        return "unknown format of the approved list"
    if not data.get("account") or not data.get("items"):
        return "the approved list has no account or no item"
    for item in data["items"]:
        missing = [name for name in ("id", *HASHED_FIELDS, "answer", "yes_at", "hash") if name not in item]
        if missing:
            return f"item {item.get('id', '?')}: missing {', '.join(missing)}"
        if item["op"] not in OPERATIONS or item["answer"] not in ANSWERS or not item["yes_at"]:
            return f"item {item['id']}: not an approved change"
        if item["hash"] != item_hash(data["account"], item):
            return f"item {item['id']}: changed after the yes; show it again"
    if data.get("code") != plan_code([item["hash"] for item in data["items"]]):
        return "the list changed after the final yes; show it again"
    return None


def load() -> tuple[dict | None, str | None]:
    """(record, None) or (None, why not)"""
    data = store.read_json(path(), None)
    if not data:
        return None, "nothing is approved yet: run recommend final"
    why = problem(data)
    return (None, why) if why else (data, None)

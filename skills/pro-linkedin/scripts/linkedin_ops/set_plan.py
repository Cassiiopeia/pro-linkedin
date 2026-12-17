"""set-plan.json: everything one yes covers (banner, headline, About, Featured cards, other sections), in entry order
{format:1, account, code, made_at, entries:[{section, action, values, before?, picture_hash?}]}
code = hash over account and entries; `profile set` enters nothing that load() does not return"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from linkedin_ops import store

FORMAT = 1
FILE_NAME = "set-plan.json"
CODE_LENGTH = 8
VALID_SECONDS = 24 * 60 * 60


def path() -> Path:
    return store.work_folder() / FILE_NAME


def file_hash(file: str) -> str:
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def code_of(account: str, entries: list[dict]) -> str:
    text = json.dumps([account, entries], sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:CODE_LENGTH]


def write(account: str, entries: list[dict]) -> dict:
    rows = [{**e, "picture_hash": file_hash(e["values"]["image"])} if e["values"].get("image") else e for e in entries]
    data = {"format": FORMAT, "account": account, "code": code_of(account, rows), "made_at": time.time(), "entries": rows}
    store.write_json(path(), data)
    return data


def load() -> tuple[dict | None, str | None]:
    """(plan, None) or (None, why not)"""
    data = store.read_json(path(), None)
    if not data:
        return None, "nothing was previewed yet"
    if data.get("format") != FORMAT:
        return None, "unknown format of the plan"
    if data["code"] != code_of(data["account"], data["entries"]):
        return None, "the plan changed after the preview; show it again"
    if time.time() - data.get("made_at", 0) > VALID_SECONDS:
        return None, "the preview is older than 24 hours; show it again"
    for entry in data["entries"]:
        image = entry["values"].get("image")
        if image and (not Path(image).is_file() or file_hash(image) != entry.get("picture_hash")):
            return None, f"a picture changed after the preview: {Path(image).name}; show it again"
    return data, None

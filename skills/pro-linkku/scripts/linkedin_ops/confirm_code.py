"""The code one yes is tied to: changes with anything in the content the person was shown"""
from __future__ import annotations

import hashlib
import json

CODE_LENGTH = 8


def code_of(content, is_compact: bool = False) -> str:
    """is_compact: 빈칸 없는 JSON (approvals, set_plan). 바꾸면 이미 받은 동의의 코드가 달라짐"""
    text = json.dumps(content, sort_keys=True, ensure_ascii=False, separators=(",", ":") if is_compact else None)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:CODE_LENGTH]

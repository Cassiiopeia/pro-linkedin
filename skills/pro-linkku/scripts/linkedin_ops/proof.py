"""What was confirmed on the real site, one row per thing to enter (proof.json)"""
from __future__ import annotations

import json
from pathlib import Path

PROOF_PATH = Path(__file__).with_name("proof.json")


def sections() -> dict:
    return json.loads(PROOF_PATH.read_text(encoding="utf-8"))["sections"]


def tasks() -> dict:
    return json.loads(PROOF_PATH.read_text(encoding="utf-8"))["tasks"]


def is_proven(name: str) -> bool:
    return bool(sections().get(name, {}).get("proven"))

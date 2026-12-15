"""Ad check: does a headline, About or post sound like an ad? static rules in ad_rules.json, no model, no site"""
import json
import re
from pathlib import Path

RULES_PATH = Path(__file__).with_name("ad_rules.json")


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def find_hits(text: str, rules: dict) -> list[dict]:
    lowered = text.lower()
    hits = []
    for rule in rules["rules"]:
        found = [word for word in rule.get("any", []) if word in lowered]
        found += [match.group(0) for pattern in rule.get("regex", []) if (match := re.search(pattern, lowered))]
        if found:
            hits.append({"rule": rule["id"], "weight": rule["weight"], "found": found[:3], "reason": rule["reason"]})
    return hits


def has_checkable_proof(text: str, rules: dict) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in rules["checkable_proof"]["regex"])


def check_text(text: str) -> dict:
    """text > hits (rule, found words, reason) > points > ad-like only if points are high and nothing is checkable"""
    rules = load_rules()
    hits = find_hits(text, rules)
    points = sum(hit["weight"] for hit in hits)
    is_checkable = has_checkable_proof(text, rules)
    # 판매 표현만으로는 광고가 아님: 확인 가능한 근거가 있으면 기준을 높임
    is_ad_like = points >= rules["always_ad_like_points"] or (points >= rules["ad_like_points"] and not is_checkable)
    return {"is_ad_like": is_ad_like, "points": points, "has_checkable_proof": is_checkable, "hits": hits}

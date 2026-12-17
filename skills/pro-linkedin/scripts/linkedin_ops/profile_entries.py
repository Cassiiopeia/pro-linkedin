"""Featured, projects, skills, experience as plan entries: wanted vs current > add, edit, reorder (delete only when listed)
Level rules shorten (senior) or ask for material (beginner); a number must be in the user's own words (source)"""
import json
from pathlib import Path

from linkedin_ops import brag, natural, profile_check

RULES_PATH = Path(__file__).with_name("profile_entries_rules.json")


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def _key(section: dict, item: dict) -> str:
    return " | ".join(str(item.get(part, "")).strip() for part in section["key"])


def _normalize(section_name: str, item) -> dict:
    """A skill may be given as plain text"""
    return {"name": str(item).strip()} if section_name == "skills" and not isinstance(item, dict) else dict(item)


def _text_of(item: dict) -> str:
    return " ".join(" ".join(value) if isinstance(value, list) else str(value) for key, value in item.items() if key in ("description", "bullets"))


def _numbers_not_in_source(item: dict) -> list[str]:
    source_numbers = {int(run) for run in brag.DIGIT_RUN.findall(str(item.get("source", "")))}
    return sorted({run for run in brag.DIGIT_RUN.findall(_text_of(item)) if int(run) not in source_numbers})


def _unnatural(item: dict) -> str:
    """설명·항목 글의 자연스러움 문제 > 사유 문장 (없으면 빈 문자열)"""
    problems = natural.check(_text_of(item), str(item.get("source", "")), "experience")
    return "; ".join(f"{p['check']} {p['detail']}" for p in problems)


def _shorten(section_name: str, items: list[dict], level: str, level_rules: dict, rules: dict, left_out: list, language: str) -> list[dict]:
    """Level limits: senior featured max, skills max, senior bullets per experience; what is dropped is listed with the reason"""
    limits = level_rules["limits"]
    if section_name == "featured" and level == "senior" and len(items) > limits["senior_featured_max_count"]:
        left_out += [{"section": section_name, "item": i.get("title"), "reason": rules["reasons"]["over_senior_limit"][language]} for i in items[limits["senior_featured_max_count"]:]]
        return items[:limits["senior_featured_max_count"]]
    if section_name == "skills" and len(items) > limits["skills_max_count"]:
        left_out += [{"section": section_name, "item": i["name"], "reason": rules["reasons"]["over_skills_limit"][language]} for i in items[limits["skills_max_count"]:]]
        return items[:limits["skills_max_count"]]
    if section_name == "experience" and level == "senior":
        shortened = []
        for item in items:
            bullets = list(item.get("bullets", []))
            if len(bullets) > rules["senior_experience_max_bullets"]:
                left_out += [{"section": section_name, "item": f"{item.get('title')}: {b}", "reason": rules["reasons"]["over_senior_limit"][language]} for b in bullets[rules["senior_experience_max_bullets"]:]]
                item = {**item, "bullets": bullets[:rules["senior_experience_max_bullets"]]}
            shortened.append(item)
        return shortened
    return items


def _plan_section(name: str, section: dict, wanted: list[dict], current: list[dict], removes: list[str], proven: str, note: str) -> list[dict]:
    """add / edit / reorder / delete (only listed) for one section; edit and delete keep `before` for undo"""
    entries, current_by_key = [], {_key(section, c): c for c in current}
    wanted_keys = [_key(section, w) for w in wanted]
    base = {"section": name, "proven_on_real_site": proven == "proven", "note": None if proven == "proven" else note}
    for position, item in enumerate(wanted):
        key = wanted_keys[position]
        fields = {field: item[field] for field in section["fields"] if field in item}
        if key not in current_by_key:
            entries.append({**base, "action": "add", "key": key, "fields": fields, "position": position + 1})
        else:
            before = {field: current_by_key[key].get(field) for field in fields}
            if before != fields:
                entries.append({**base, "action": "edit", "key": key, "fields": fields, "before": before})
    kept_current = [k for k in current_by_key if k in wanted_keys]
    if kept_current and kept_current != [k for k in wanted_keys if k in current_by_key]:
        entries.append({**base, "action": "reorder", "key": name, "order": [k for k in wanted_keys if k in current_by_key], "before_order": kept_current})
    for key in removes:
        if key in current_by_key:
            entries.append({**base, "action": "delete", "key": key, "before": current_by_key[key]})
    return entries


def build_plan(plan_input: dict) -> dict:
    """level + wanted + current > entries (with undo data), left out, refused, questions for a thin section"""
    rules, level_rules = load_rules(), profile_check.load_rules()
    level, language = plan_input.get("level"), plan_input.get("language", "ko")
    if level not in level_rules["levels"]:
        return {"ok": False, "code": "level_needed", "summary": "level must be beginner, junior or senior", "next": "confirm the level with the user"}
    entries, left_out, refused, questions = [], [], [], []
    for name, section in rules["sections"].items():
        if name not in plan_input.get("wanted", {}) and name not in plan_input.get("current", {}):
            continue
        accepted = []
        for raw in plan_input.get("wanted", {}).get(name, []):
            item = _normalize(name, raw)
            unknown_fields = sorted(set(item) - set(section["fields"]) - {"source"})
            if unknown_fields:
                # 모르는 칸은 조용히 버리지 않고 거부 (#66)
                refused.append({"section": name, "item": _key(section, item), "reason": f"unknown field {', '.join(unknown_fields)}; allowed: {', '.join(section['fields'])}, source"})
            elif _text_of(item) and not item.get("source"):
                refused.append({"section": name, "item": _key(section, item), "reason": rules["reasons"]["source_missing"][language]})
            elif _numbers_not_in_source(item):
                refused.append({"section": name, "item": _key(section, item), "reason": rules["reasons"]["number_not_in_source"][language] + ": " + ", ".join(_numbers_not_in_source(item))})
            elif _unnatural(item):
                refused.append({"section": name, "item": _key(section, item), "reason": _unnatural(item)})
            else:
                accepted.append(item)
        accepted = _shorten(name, accepted, level, level_rules, rules, left_out, language)
        current = [_normalize(name, c) for c in plan_input.get("current", {}).get(name, [])]
        entries += _plan_section(name, section, accepted, current, plan_input.get("remove", {}).get(name, []),
                                 rules["section_proof_status"][name], rules["unproven_note"][language])
        if name == "featured" and len(accepted) < level_rules["levels"][level]["featured_min_count"]:
            questions += level_rules["levels"][level]["questions"][language]
    summary = f"{level}: {len(entries)} entries, {len(left_out)} left out, {len(refused)} refused"
    return {"ok": not refused, "code": "ok" if not refused else "entries_need_changes", "level": level, "entries": entries,
            "left_out": left_out, "refused": refused, "ask_user": questions, "summary": summary,
            "next": "show the plan to the user; apply one entry at a time with a read-back (needs `profile apply`, #61)"}


def entries_command(args) -> dict:
    """profile entries: JSON in (level, wanted, current, remove), plan out"""
    import sys
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    plan_input = json.loads(raw)
    # 섹션별 객체여야 하는 입력 (list 로 주면 트레이스백 대신 안내)
    wrong_shape = [key for key in ("wanted", "current", "remove") if not isinstance(plan_input.get(key, {}), dict)]
    if wrong_shape:
        return {"ok": False, "code": "bad_input", "summary": f"{', '.join(wrong_shape)} must be an object keyed by section",
                "next": 'e.g. {"level": "junior", "wanted": {"featured": [{"title": "...", "source": "..."}]}, "current": {}, "remove": {}}'}
    return build_plan(plan_input)

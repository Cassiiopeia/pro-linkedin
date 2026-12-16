"""CLI handlers of the profile side: check now; read, plan and apply come with the recipes"""
import json
import sys

from linkedin_ops import profile_apply, profile_check, profile_entries, profile_read, profile_text


def check_command(args) -> dict:
    """profile check: score a profile snapshot (JSON) against its own level; text-plan and text-check go to profile_text"""
    if args.action == "entries":
        return profile_entries.entries_command(args)
    if args.action in ("text-plan", "text-check"):
        return text_command(args, args.action)
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    data = json.loads(raw)
    result = profile_check.check_profile(data.get("snapshot", data), args.lang, args.level)
    top_gap = result["gaps"][0]["section"] if result["gaps"] else "none"
    return {**result, "summary": f"{result['level']} profile, score {result['score']} of 100, biggest gap: {top_gap}"}


def profile_command(args) -> dict:
    """profile check | text-plan | text-check | entries | apply"""
    if args.action == "read":
        if not args.out:
            return {"ok": False, "code": "bad_args", "error": "profile read needs --out DIR (a private folder)"}
        return profile_read.read_profile(args.out, args.max_loads)
    return profile_apply.apply_command(args) if args.action == "apply" else check_command(args)


def text_command(args, action: str) -> dict:
    """profile text-plan | text-check: facts and level in; limits and structure, or the verdict on the three variants out"""
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    data = json.loads(raw)
    return profile_text.build_plan(data) if action == "text-plan" else profile_text.check_variants(data)

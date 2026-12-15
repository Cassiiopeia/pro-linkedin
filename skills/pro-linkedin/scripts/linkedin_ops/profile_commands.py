"""CLI handlers of the profile side: check now; read, plan and apply come with the recipes"""
import json
import sys

from linkedin_ops import profile_apply, profile_check


def check_command(args) -> dict:
    """profile check: score a profile snapshot (JSON) against its own level; the snapshot comes from `profile read` later"""
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    result = profile_check.check_profile(json.loads(raw), args.lang, args.level)
    top_gap = result["gaps"][0]["section"] if result["gaps"] else "none"
    return {**result, "summary": f"{result['level']} profile, score {result['score']} of 100, biggest gap: {top_gap}"}


def profile_command(args) -> dict:
    """profile check | apply"""
    return profile_apply.apply_command(args) if args.action == "apply" else check_command(args)

"""CLI handlers of the profile side: check now; read, plan and apply come with the recipes"""
import json
import sys
import time

from linkedin_ops import paths, profile_apply, profile_check, profile_entries, profile_read, profile_set, profile_text, store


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
    """profile check | text-plan | text-check | entries | apply | set"""
    if args.action == "set":
        return profile_set.command(args)
    if args.action == "read":
        out = args.out or str(store.work_folder() / "profile" / time.strftime("%Y%m%d-%H%M%S"))
        result = profile_read.read_profile(out, args.max_loads)
        if result["ok"]:
            cli = paths.cli_command()
            result["next"] = (f"{cli} github connect (their own work, for better suggestions), then "
                              f"{cli} recommend --input {result['path']} [--facts projects.json] --lang ko|en")
        return result
    return profile_apply.apply_command(args) if args.action == "apply" else check_command(args)


def text_command(args, action: str) -> dict:
    """profile text-plan | text-check: facts and level in; limits and structure, or the verdict on the two variants out"""
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    data = json.loads(raw)
    return profile_text.build_plan(data) if action == "text-plan" else profile_text.check_variants(data)

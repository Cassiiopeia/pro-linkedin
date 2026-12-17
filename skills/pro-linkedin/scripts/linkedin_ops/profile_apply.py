"""profile apply: one saved plan, one yes, entries one by one, read-back per section, resume after a stop
Plan: {"entries": [{"action", "values"}]} or a `brag plan` result with the written post ("brag_plan", "post_text")"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import time
from pathlib import Path

from linkedin_ops import browser, commands, drafts, history, load_guard, paths, recipes, store

CODE_LENGTH = 8
PACE_WAIT_CAP_SECONDS = 600
# action > (read kind, value that names the entry, undo action); the read-back finds the entry by that value
ENTRY_KINDS = {
    "post": ("posts", "text", "post-delete"),
    "award-add": ("honors", "title", "award-delete"),
    "cert-add": ("certifications", "name", "cert-delete"),
    "education-add": ("education", "school", "education-delete"),
    "featured-add": ("featured", "title", None),  # no delete recipe yet: the user removes it by hand
}
# brag section name > action; month and year come from the section's `issue_date`
SECTION_ACTIONS = {"honors_awards": "award-add", "licenses_certifications": "cert-add", "featured": "featured-add"}
DATE_PATTERN = re.compile(r"^(\d{4})(?:-(\d{1,2}))?")


def _state_path() -> Path:
    folder = store.work_folder() / "apply"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "current.json"


def entries_from_brag(brag_plan: dict, post_text: str, post_image: str | None = None) -> list[dict]:
    """`brag plan` > post entry + the matching section entry (a section without a recipe is refused by the caller)"""
    post = {"action": "post", "values": {"text": post_text, **({"image": post_image} if post_image else {})}}
    section = brag_plan.get("section_entry")
    if not section:
        return [post]
    fields = dict(section["fields"])
    action = SECTION_ACTIONS.get(section["section"], section["section"])
    found = DATE_PATTERN.match(fields.pop("issue_date", ""))
    date = {"year": found.group(1), **({"month": str(int(found.group(2)))} if found.group(2) else {})} if found else {}
    renames = {"issuer": "organization"} if action == "cert-add" else {}
    return [post, {"action": action, "values": {**{renames.get(k, k): v for k, v in fields.items()}, **date}}]


def entry_from_profile_entries(item: dict) -> dict:
    """`profile entries` row (section, action add|edit|reorder|delete, fields) > native entry; only add has a recipe"""
    return {"action": f"{item['section']}-{item['action']}", "values": item.get("fields", {}),
            "is_proven": item.get("proven_on_real_site", False)}


def load_plan(path: str) -> list[dict]:
    """One plan format in, three ways to write it: native entries, a `brag plan` result, or a `profile entries` plan"""
    raw = json.loads(sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig"))
    entries = [entry_from_profile_entries(item) if "section" in item and "values" not in item else item for item in raw.get("entries", [])]
    if "brag_plan" in raw:
        return entries_from_brag(raw["brag_plan"], raw["post_text"], raw.get("post_image")) + entries
    return entries


def plan_code(entries: list[dict], image_hashes: list[str | None]) -> str:
    """Changes with any action or value: the one yes covers exactly this list"""
    content = json.dumps([{"action": e["action"], "values": e["values"]} for e in entries] + [image_hashes], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(content.encode()).hexdigest()[:CODE_LENGTH]


def check_entry(entry: dict) -> tuple[str | None, dict]:
    """(why it cannot run, the draft as it would be entered): checked before anything is entered"""
    if entry["action"] not in ENTRY_KINDS:
        return f"{entry['action']}: no recipe yet for this entry; supported: {', '.join(ENTRY_KINDS)}", {}
    recipe = recipes.load(entry["action"])
    if (recipe.get("is_learned") is False or entry.get("is_proven") is False) and not recipes.is_local_site():
        return f"{entry['action']}: labels not learned on the real site yet (learning run first)", {}
    try:
        draft = drafts.build(entry["action"], entry["values"])
        drafts.discard(draft["id"])
    except (drafts.DraftError, ValueError) as error:
        return f"{entry['action']}: {error}", {}
    return None, draft


def _shown(entry: dict) -> dict:
    """승인 화면 값: 파일은 경로 대신 이름과 크기"""
    values = dict(entry["values"])
    if values.get("image"):
        image = Path(values["image"]).expanduser()
        values["image"] = f"{image.name} ({image.stat().st_size // 1024} KB)"
    return values


def preview(entries: list[dict]) -> dict:
    checked = [check_entry(e) for e in entries]
    problems = [problem for problem, _ in checked if problem]
    if problems:
        return {"ok": False, "code": "bad_plan", "problems": problems, "summary": f"{len(problems)} problem(s) in the plan",
                "next": "fix the plan; nothing was entered or sent"}
    # 기본값(공개 범위, 댓글)을 채운 값을 보여 주고 그대로 실행
    entries = [{"action": e["action"], "values": {**e["values"], **draft["values"]}} for e, (_, draft) in zip(entries, checked)]
    code = plan_code(entries, [draft["image_hash"] for _, draft in checked])
    state = {"code": code, "entries": [{"n": n, "action": e["action"], "values": e["values"], "status": "pending"}
                                       for n, e in enumerate(entries, 1)], "page_loads": 0, "seconds": 0.0}
    store.write_json(_state_path(), state)
    return {"ok": True, "code": "ok", "confirm_code": code,
            "entries": [{"n": s["n"], "action": s["action"], "values": _shown(s)} for s in state["entries"]],
            "summary": f"{len(entries)} entries planned; nothing was entered or sent",
            "next": f"show the entries to the user, with visibility, comments and picture; after one yes: profile apply --confirm {code}"}


# 버튼을 누르기 전에 거절된 경우 (다시 시도 가능)
NOT_PRESSED_CODES = ("too_soon", "daily_limit_reached", "not_ready", "confirm_mismatch", "busy")


def _wait_for_pace() -> dict | None:
    """Real site: wait out the gap between two final presses; stop for the day at the daily limit"""
    if recipes.is_local_site():
        return None
    refusal = history.pacing_refusal(store.settings(), False)
    if refusal and refusal["code"] == "too_soon" and refusal["wait_seconds"] <= PACE_WAIT_CAP_SECONDS:
        time.sleep(refusal["wait_seconds"] + 1)
        return None
    return refusal


def _run_entry(entry: dict, save=lambda: None) -> dict:
    """prepare > fill > submit through the same guarded commands as one-by-one use; returns the failing result or None"""
    stopped = _wait_for_pace()
    if stopped:
        return stopped
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
        json.dump(entry["values"], handle, ensure_ascii=False)
    try:
        prepared = commands.prepare_command(argparse.Namespace(action=entry["action"], input=handle.name))
    finally:
        Path(handle.name).unlink(missing_ok=True)
    if not prepared.get("draft"):
        return prepared
    loads = 0
    filled = commands.fill_command(argparse.Namespace(draft=prepared["draft"]))
    loads += filled.get("page_loads", 0)
    entry["page_loads"] = loads
    if not filled.get("ok", True):
        return filled
    entry["switches"], entry["shots"] = filled.get("switches") or {}, [filled.get("screenshot")]
    if "absent" in entry["switches"].values():  # (저장 전) 알림 스위치를 OFF 로 읽지 못하면 누르지 않음
        return {"ok": False, "code": "switch_not_proven", "error": "the share-with-network switch was not found and read as off; nothing was saved",
                "next": "look at the form, record the switch label, then resume"}
    # (누르기 전 저장) 여기서 끊기면 resume 은 다시 누르지 않고 확인부터 요청
    entry["status"] = "unknown"
    save()
    try:
        submitted = commands.submit_command(argparse.Namespace(draft=prepared["draft"], confirm=filled["confirm_code"]))
    except browser.BrowserError as error:
        if error.code == "browser_not_open":  # 누르지 못한 것이 확실
            entry["status"] = "pending"
        raise
    entry["page_loads"] = loads + submitted.get("page_loads", 0)
    entry["shots"].append(submitted.get("screenshot"))
    if submitted.get("pressed") is False or submitted.get("code") in NOT_PRESSED_CODES:
        entry["status"] = "pending"
    return submitted if not submitted.get("ok", True) else None


def _read_back(state: dict) -> None:
    """One read per section (not per entry): each finished entry must be listed; its id feeds the undo data"""
    done = [e for e in state["entries"] if e["status"] == "done" and "created_id" not in e]
    for kind in dict.fromkeys(ENTRY_KINDS[e["action"]][0] for e in done):
        read = commands.read_command(argparse.Namespace(what=kind, url=None, limit=20))
        state["page_loads"] += read.get("page_loads", 0)
        rows = read.get("posts") if kind == "posts" else read.get("entries")
        for entry in (e for e in done if ENTRY_KINDS[e["action"]][0] == kind):
            wanted = " ".join(str(entry["values"][ENTRY_KINDS[entry["action"]][1]]).split())[:60]
            matches = [r for r in rows or [] if wanted in " ".join(str(r.get("text", "")).split())]
            entry["is_read_back"] = bool(matches)
            if matches:
                row = matches[0] if kind == "posts" else matches[-1]
                entry["created_id"] = row.get("activity") or row.get("id")
                undo_action = ENTRY_KINDS[entry["action"]][2]
                if not undo_action:
                    entry["undo_note"] = "no undo action yet: remove this entry by hand on the site"
                    continue
                entry["undo"] = {"action": undo_action, "values": (
                    {"activity": entry["created_id"], "quote": wanted} if kind == "posts"
                    else {"id": entry["created_id"], ENTRY_KINDS[entry["action"]][1]: entry["values"][ENTRY_KINDS[entry["action"]][1]]})}


def _summary(state: dict, stop: dict | None) -> dict:
    left = [e["n"] for e in state["entries"] if e["status"] != "done"]
    rows = [{k: e.get(k) for k in ("n", "action", "status", "seconds", "page_loads", "is_read_back", "created_id", "undo", "undo_note", "switches", "shots")}
            for e in state["entries"]]
    base = {"entries": rows, "page_loads": state["page_loads"], "seconds": round(state["seconds"], 1), "left": left,
            "page_loads_24h": len(load_guard.loads_last_day())}
    if not stop and not left:
        return {"ok": True, "code": "ok", **base, "summary": f"{len(rows)} of {len(rows)} entries done and read back, "
                f"{state['page_loads']} page loads, {round(state['seconds'])} s"}
    why = (stop or {}).get("code", "stopped")
    return {"ok": False, "code": why, **base, "summary": f"stopped at entry {left[0]}: {why}; entries left: {left}",
            "error": (stop or {}).get("error"), "next": (stop or {}).get("next") or "profile apply --resume",
            **{key: (stop or {})[key] for key in ("ask_user", "signed_in_as") if key in (stop or {})}}


# 이 멈춤 뒤에는 읽지 않음 (사이트를 더 열지 않음)
NO_READ_BACK_CODES = ("forced_stop", "protection_check", "paused_after_check", "page_load_ceiling", "run_cap_reached")


def apply(confirm: str | None, is_resume: bool, resolved: str | None, stop_after: int | None = None) -> dict:
    state = store.read_json(_state_path(), None)
    if not state:
        return {"ok": False, "code": "no_plan", "summary": "no saved plan", "next": "profile apply --plan FILE"}
    if not is_resume and confirm != state["code"]:
        return {"ok": False, "code": "confirm_mismatch", "error": "the code does not match the plan the user saw",
                "next": "show the plan again and use its confirm_code"}
    if resolved:  # the user looked at the site: `N:done` or `N:retry` for an entry whose result was unknown
        number, _, outcome = resolved.partition(":")
        for entry in state["entries"]:
            if str(entry["n"]) == number and entry["status"] == "unknown" and outcome in ("done", "retry"):
                entry["status"] = "done" if outcome == "done" else "pending"
    stop = None
    for entry in state["entries"]:
        if entry["status"] == "unknown":
            stop = {"code": "entry_unknown", "error": f"entry {entry['n']} was pressed but not proven; check the site",
                    "next": f"profile apply --resume --resolve {entry['n']}:done (it is there) or {entry['n']}:retry"}
            break
        if entry["status"] == "done":
            continue
        if stop_after is not None and entry["n"] > stop_after:
            stop = {"code": "forced_stop", "error": f"stopped after entry {stop_after} as asked", "next": "profile apply --resume"}
            break
        started = time.time()
        try:
            failed = _run_entry(entry, lambda: store.write_json(_state_path(), state))
        except browser.BrowserError as error:
            failed = {"ok": False, "code": error.code, "error": str(error), "next": error.next_step}
        entry["seconds"] = round(time.time() - started, 1)
        state["page_loads"] += entry.get("page_loads", 0)
        state["seconds"] += entry["seconds"]
        if failed:
            stop = failed
            break
        entry["status"] = "done"
        store.write_json(_state_path(), state)  # saved after every entry: a stop never loses what is done
    started = time.time()
    if (stop or {}).get("code") not in NO_READ_BACK_CODES:
        _read_back(state)
    state["seconds"] += time.time() - started
    store.write_json(_state_path(), state)
    history.log_run({"action": "profile-apply", "stage": "apply", "ok": not stop, "code": (stop or {}).get("code"),
                     "done": [e["n"] for e in state["entries"] if e["status"] == "done"]})
    return _summary(state, stop)


def apply_command(args) -> dict:
    """profile apply --plan F (preview) | --confirm CODE (run) | --resume [--resolve N:done|retry]"""
    if args.plan and (args.confirm or args.resume):
        return {"ok": False, "code": "bad_args", "error": "--plan only previews; run it with --confirm or --resume alone",
                "next": "profile apply --confirm CODE"}
    if args.plan:
        return preview(load_plan(args.plan))
    return apply(args.confirm, args.resume, args.resolve, args.stop_after)

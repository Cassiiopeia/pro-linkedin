"""profile apply: one saved plan, one yes, entries one by one, read-back per section, resume after a stop
Plan: {"entries": [{"action", "values"}]} or a `brag plan` result with the written post ("brag_plan", "post_text")"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
from pathlib import Path

from linkedin_ops import confirm_code, browser, commands, drafts, history, load_guard, paths, profile_apply_approved, recipes, store, start

PACE_WAIT_CAP_SECONDS = 600
# action > (read kind, value that names the entry, undo action); the read-back finds the entry by that value
ENTRY_KINDS = {
    # 읽기 종류 None: 제출 때 화면에서 이미 확인 (폼 다시 열기, 목록에서 사라짐)
    "headline-edit": (None, "headline", "headline-edit"),
    "about-edit": (None, "about", "about-edit"),
    "post-delete": (None, "activity", None),
    "comment-delete": (None, "who", None),
    "award-delete": (None, "id", None),
    "cert-delete": (None, "id", None),
    "education-delete": (None, "id", None),
    "post": ("posts", "text", "post-delete"),
    "award-add": ("honors", "title", "award-delete"),
    "cert-add": ("certifications", "name", "cert-delete"),
    "education-add": ("education", "school", "education-delete"),
    "featured-add": ("featured", "title", None),  # no delete recipe yet: the user removes it by hand
}
# brag section name > action; month and year come from the section's `issue_date`
SECTION_ACTIONS = {"honors_awards": "award-add", "licenses_certifications": "cert-add", "featured": "featured-add"}
DATE_PATTERN = re.compile(r"^(\d{4})(?:-(\d{1,2}))?")


def _done_path() -> Path:
    """마지막으로 실행한 계획: 되돌리기의 원본 (되돌리기 미리보기가 현재 계획을 덮어써도 남음)"""
    return _state_path().with_name("done.json")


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
    """Changes with any action, value or expected old value: the one yes covers exactly this list"""
    content = [{"action": e["action"], "values": e["values"], "before": e.get("before")} for e in entries] + [image_hashes]
    return confirm_code.code_of(content)


def is_unlearned(entry: dict) -> bool:
    """실제 사이트에서 아직 배우지 않은 화면"""
    if entry["action"] not in ENTRY_KINDS or recipes.is_local_site():
        return False
    return recipes.load(entry["action"]).get("is_learned") is False or entry.get("is_proven") is False


def check_entry(entry: dict) -> tuple[str | None, dict]:
    """(why it cannot run, the draft as it would be entered): checked before anything is entered"""
    if entry["action"] not in ENTRY_KINDS:
        return f"{entry['action']}: no recipe yet for this entry; supported: {', '.join(ENTRY_KINDS)}", {}
    if is_unlearned(entry):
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


def preview(entries: list[dict], meta: dict | None = None) -> dict:
    checked = [check_entry(e) for e in entries]
    problems = [problem for problem, _ in checked if problem]
    if problems:
        code = "not_learned" if any(is_unlearned(e) for e in entries) else "bad_plan"
        return {"ok": False, "code": code, "problems": problems, "summary": f"{len(problems)} problem(s) in the plan",
                "next": "fix the plan; nothing was entered or sent"}
    # 기본값(공개 범위, 댓글)을 채운 값을 보여 주고 그대로 실행
    entries = [{**{k: e[k] for k in ("before", "approval_key") if k in e}, "action": e["action"], "values": {**e["values"], **draft["values"]}}
               for e, (_, draft) in zip(entries, checked)]
    meta = meta or {}
    # 승인 목록이면 최종 yes 의 코드가 곧 그 목록의 코드
    code = meta.get("approved_code") or plan_code(entries, [draft["image_hash"] for _, draft in checked])
    state = {"code": code, "entries": [{**e, "n": n, "status": "pending"}
                                       for n, e in enumerate(entries, 1)], "page_loads": 0, "seconds": 0.0,
             "created": time.time(), **meta}
    store.write_json(_state_path(), state)
    return {"ok": True, "code": "ok", "confirm_code": code,
            "entries": [{"n": s["n"], "action": s["action"], "values": _shown(s), **({"before": s["before"]} if "before" in s else {})}
                        for s in state["entries"]],
            "not_yet": meta.get("not_yet", []),
            "summary": f"{len(entries)} entries planned; nothing was entered or sent",
            "next": f"show the entries to the user, with visibility, comments and picture; after one yes: profile apply --confirm {code}"}


def _wait_for_pace() -> dict | None:
    """Real site: wait out the gap between two final presses; stop for the day at the daily limit"""
    if recipes.is_local_site():
        return None
    refusal = history.pacing_refusal(store.settings(), False)
    if refusal and refusal["code"] == "too_soon" and refusal["wait_seconds"] <= PACE_WAIT_CAP_SECONDS:
        time.sleep(refusal["wait_seconds"] + 1)
        return None
    return refusal


# 버튼을 누르기 전에 거절된 경우 (다시 시도 가능)
NOT_PRESSED_CODES = ("too_soon", "daily_limit_reached", "not_ready", "confirm_mismatch", "busy")
TEXT_ACTIONS = profile_apply_approved.APPROVED_ONLY_ACTIONS


def _plain(text: str) -> str:
    """무시하는 차이: NBSP, 줄 끝 공백, 처음과 끝의 빈 줄. 문단 사이 빈 줄은 내용"""
    lines = str(text).replace("\r\n", "\n").replace("\xa0", " ").split("\n")
    return "\n".join(line.rstrip() for line in lines).strip("\n")


def _differs(current: dict, expected: dict) -> list[str]:
    return [name for name, value in expected.items() if name in current and _plain(current[name]) != _plain(value)]


def _listed_id(row: dict) -> str | None:
    return row.get("activity") or row.get("id")


def _record_ids_before(entry: dict) -> int:
    """(추가 전) 이미 있는 항목의 id: 되돌리기가 예전 것을 고르지 않게 함. Returns page loads"""
    kind = ENTRY_KINDS[entry["action"]][0]
    if not kind or "ids_before" in entry:
        return 0
    read = commands.read_command(argparse.Namespace(what=kind, url=None, limit=20))
    if read.get("ok"):
        entry["ids_before"] = [_listed_id(row) for row in read.get("posts" if kind == "posts" else "entries") or []]
    return read.get("page_loads", 0)


def _run_entry(entry: dict, save=lambda: None) -> dict:
    """prepare > fill > submit through the same guarded commands as one-by-one use; returns the failing result or None"""
    stopped = _wait_for_pace()
    if stopped:
        return stopped
    loads = _record_ids_before(entry)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
        json.dump(entry["values"], handle, ensure_ascii=False)
    try:
        prepared = commands.prepare_command(argparse.Namespace(action=entry["action"], input=handle.name, is_from_apply=True, known=entry.get("before")))
    finally:
        Path(handle.name).unlink(missing_ok=True)
    if not prepared.get("draft"):
        return prepared
    filled = commands.fill_command(argparse.Namespace(draft=prepared["draft"], pick=None, images=None))
    loads += filled.get("page_loads", 0)
    entry["page_loads"] = loads
    if not filled.get("ok", True):
        return filled
    entry["switches"], entry["shots"] = filled.get("switches") or {}, [filled.get("screenshot")]
    current = filled.get("before") or {}
    entry.setdefault("before_value", current)
    if entry["action"] in TEXT_ACTIONS:
        if not _differs(current, entry["values"]):  # 이미 그 글: 누르지 않음
            entry["is_already_there"] = True
            return None
        changed = _differs(current, entry.get("before") or {})
        if changed:  # (저장 전) 미리보기 뒤에 누가 고친 칸은 덮어쓰지 않음
            return {"ok": False, "code": "changed_since_preview", "fields": changed, "current": {n: current[n] for n in changed},
                    "error": "the text on the site is not the one the user saw as current; nothing was saved",
                    "next": "show the current text, make a new list and ask again"}
    if "absent" in entry["switches"].values():  # (저장 전) 알림 스위치를 OFF 로 읽지 못하면 누르지 않음
        return {"ok": False, "code": "switch_not_proven", "error": "the share-with-network switch was not found and read as off; nothing was saved",
                "next": "look at the form, record the switch label, then resume"}
    # (누르기 전 저장) 여기서 끊기면 resume 은 다시 누르지 않고 확인부터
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


def _find_added(state: dict, entry: dict) -> None:
    """결과를 모르는 추가 항목: 다시 누르지 않고 목록에서 찾음. 있으면 done, 없거나 불확실하면 unknown 유지"""
    entry["status"] = "done"
    _read_back(state)
    if not entry.get("created_id"):  # 새로 생긴 것이 증명되지 않으면 done 아님
        entry["status"] = "unknown"
        entry.pop("is_read_back", None)


def _read_back(state: dict) -> None:
    """One read per section (not per entry): each finished entry must be listed; its id feeds the undo data"""
    done = [e for e in state["entries"] if e["status"] == "done" and "created_id" not in e and "is_read_back" not in e]
    for entry in (e for e in done if ENTRY_KINDS[e["action"]][0] is None):
        _, name, undo_action = ENTRY_KINDS[entry["action"]]
        entry["is_read_back"] = True
        old = entry.get("before_value", {}).get(name)
        if undo_action and old is not None:
            entry["undo"] = {"action": undo_action, "values": {name: old}, "before": {name: entry["values"][name]}}
    done = [e for e in done if ENTRY_KINDS[e["action"]][0]]
    for kind in dict.fromkeys(ENTRY_KINDS[e["action"]][0] for e in done):
        read = commands.read_command(argparse.Namespace(what=kind, url=None, limit=20))
        state["page_loads"] += read.get("page_loads", 0)
        rows = read.get("posts") if kind == "posts" else read.get("entries")
        for entry in (e for e in done if ENTRY_KINDS[e["action"]][0] == kind):
            key = ENTRY_KINDS[entry["action"]][1]
            # 글은 목록이 읽어 온 만큼(150자) 비교: 시작만 같은 지난 글 제외
            wanted = " ".join(str(entry["values"][key]).split())[:150 if kind == "posts" else 60]
            matches = [r for r in rows or [] if wanted in " ".join(str(r.get("text", "")).split())]
            entry["is_read_back"] = bool(matches)
            if not matches:
                continue
            before = entry.get("ids_before")
            # id 는 섹션마다 따로 매겨짐: 같은 칸(읽기 종류)에서 이미 잡은 것만 제외
            used = {e.get("created_id") for e in state["entries"] if ENTRY_KINDS[e["action"]][0] == kind}
            new = [r for r in matches if before is not None and _listed_id(r) not in before and _listed_id(r) not in used]
            if before is not None and not new:  # (같은 글자를 가진 예전 항목만 보임: 새 것은 확인 안 됨)
                entry["is_read_back"] = False
            if len(new) != 1:
                entry["undo_note"] = "the new entry could not be told apart from older ones: remove it by hand on the site"
                continue
            entry["created_id"] = _listed_id(new[0])
            undo_action = ENTRY_KINDS[entry["action"]][2]
            if not undo_action:
                entry["undo_note"] = "no undo action yet: remove this entry by hand on the site"
                continue
            entry["undo"] = {"action": undo_action, "values": (
                {"activity": entry["created_id"], "quote": wanted[:60]} if kind == "posts"
                else {"id": entry["created_id"], key: entry["values"][key]})}


def _lacks_undo(entry: dict) -> bool:
    """바꿨는데 되돌리기 기록이 없는 항목 (되돌리는 방법이 원래 없는 action 은 제외)"""
    return bool(ENTRY_KINDS[entry["action"]][2]) and not entry.get("undo")


def _undo_stop(entry: dict) -> dict:
    n = entry["n"]
    return {"code": "undo_missing", "error": f"entry {n} was saved but has no undo record; nothing further was saved",
            "next": f"tell the user that entry {n} is on the profile and can only be taken back by hand; "
                    f"after a yes to go on: profile apply --resume --resolve {n}:done"}


def _summary(state: dict, stop: dict | None) -> dict:
    left = [e["n"] for e in state["entries"] if e["status"] not in ("done", "skipped")]
    rows = [{k: e.get(k) for k in ("n", "action", "status", "values", "before_value", "is_already_there", "seconds", "page_loads", "is_read_back", "created_id", "undo", "undo_note", "switches", "shots")}
            for e in state["entries"]]
    for row, entry in zip(rows, state["entries"]):
        row["picture"] = next((shot for shot in reversed(entry.get("shots") or []) if shot), None)
    done = [e["n"] for e in state["entries"] if e["status"] == "done"]
    skipped = [{"n": e["n"], "action": e["action"], **e["skipped"]} for e in state["entries"] if e["status"] == "skipped"]
    base = {"done": done, "skipped": skipped, "not_yet": state.get("not_yet", []),
            "take_back": "profile apply --undo" if done and not state.get("is_undo") else None, "entries": rows, "page_loads": state["page_loads"], "seconds": round(state["seconds"], 1), "left": left,
            "page_loads_24h": len(load_guard.loads_last_day())}
    unread = [e["n"] for e in state["entries"] if e["status"] == "done" and e.get("is_read_back") is False and not e.get("is_user_confirmed")]
    if not stop and not left and unread:
        return {"ok": False, "code": "not_read_back", **base, "unread": unread,
                "error": f"entries {unread} were pressed but not found when read back",
                "summary": f"{len(done) - len(unread)} of {len(rows)} entries read back; not proven: {unread}",
                "next": "do not enter them again; look at the profile and tell the user which ones are missing"}
    by_user = [e["n"] for e in state["entries"] if e.get("is_user_confirmed") and e.get("is_read_back") is False]
    if not stop and not left:
        return {"ok": True, "code": "ok", **base, "summary": (f"confirmed by the user, not read back: {by_user}; " if by_user else "") +
                f"{len(done) - len(by_user)} of {len(rows)} entries done and read back (saved field reopened, the profile page was not read), "
                f"{len(skipped)} left as they are, "
                f"{state['page_loads']} page loads, {round(state['seconds'])} s"}
    why = (stop or {}).get("code", "stopped")
    where = f"stopped at entry {left[0]}" if left else "stopped after the last entry"
    return {"ok": False, "code": why, **base, "summary": f"{where}: {why}; entries left: {left}",
            "error": (stop or {}).get("error"), "next": (stop or {}).get("next") or "profile apply --resume",
            **{key: (stop or {})[key] for key in ("ask_user", "signed_in_as", "candidates", "step") if key in (stop or {})},
            **profile_apply_approved.unsaved_texts(state["entries"], why)}


# 이 멈춤 뒤에는 읽지 않음 (사이트를 더 열지 않음)
NO_READ_BACK_CODES = ("forced_stop", "protection_check", "paused_after_check", "page_load_ceiling", "run_cap_reached")


def apply(confirm: str | None, is_resume: bool, resolved: str | None, stop_after: int | None = None) -> dict:
    state = store.read_json(_state_path(), None)
    if not state:
        return {"ok": False, "code": "no_plan", "summary": "no saved plan", "next": "profile apply --plan FILE"}
    if not is_resume and confirm != state["code"]:
        return {"ok": False, "code": "confirm_mismatch", "error": "the code does not match the plan the user saw",
                "next": "show the plan again and use its confirm_code"}
    if is_resume and state.get("confirmed_code") != state["code"]:  # --resume 은 이미 yes 받은 목록만 이어감
        return {"ok": False, "code": "not_confirmed", "error": "this plan never got a yes; nothing was entered or sent",
                "next": f"show the plan again; after a yes: profile apply --confirm {state['code']}"}
    stopped = profile_apply_approved.run_refusal(state)
    if stopped:
        return stopped
    state["confirmed_code"] = state["code"]
    store.write_json(_state_path(), state)
    if resolved:  # the user looked at the site: `N:done` or `N:retry` for an entry whose result was unknown
        number, _, outcome = resolved.partition(":")
        for entry in state["entries"]:
            if str(entry["n"]) == number and entry["status"] == "unknown" and outcome in ("done", "retry"):
                entry["status"] = "done" if outcome == "done" else "pending"
                entry["is_user_confirmed"] = outcome == "done"
            elif str(entry["n"]) == number and outcome == "done":
                entry.pop("is_undo_missing", None)  # 되돌리기 없이 남은 것을 본인이 확인함
    stop = None
    for entry in state["entries"]:
        if entry["status"] == "unknown" and entry["action"] in TEXT_ACTIONS:
            entry["status"] = "pending"  # 글 바꾸기: 폼을 먼저 읽고 판단
        elif entry["status"] == "unknown" and not entry["action"].endswith("-delete"):
            _find_added(state, entry)
        if entry["status"] == "unknown":
            stop = {"code": "entry_unknown", "error": f"entry {entry['n']} was pressed but not proven; check the site",
                    "next": f"profile apply --resume --resolve {entry['n']}:done (it is there) or {entry['n']}:retry"}
            break
        if entry["status"] == "done" and entry.get("is_undo_missing"):
            stop = _undo_stop(entry)
            break
        if entry["status"] in ("done", "skipped"):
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
        if failed and state.get("is_undo") and failed.get("code") == "changed_since_preview":
            # 손으로 고친 항목: 건너뛰고 나머지는 되돌림. 덮어쓰기는 새 yes
            entry["status"] = "skipped"
            entry["skipped"] = {"current": failed["current"], "ours": entry.get("before"), "original": entry["values"]}
            continue
        if failed:
            stop = failed
            break
        entry["status"] = "done"
        store.write_json(_state_path(), state)  # saved after every entry: a stop never loses what is done
        # 다음 저장 전에 방금 것의 되돌리기 기록부터 확보 (확보 못 하면 여기서 멈춤)
        started = time.time()
        _read_back(state)
        state["seconds"] += time.time() - started
        if _lacks_undo(entry):
            entry["is_undo_missing"] = True
            stop = _undo_stop(entry)
            break
    started = time.time()
    if (stop or {}).get("code") not in NO_READ_BACK_CODES:
        _read_back(state)
    state["seconds"] += time.time() - started
    store.write_json(_state_path(), state)
    profile_apply_approved.remember_applied(state["entries"])
    for entry in (e for e in state["entries"] if e["status"] == "done" and e["action"] in TEXT_ACTIONS):
        name, value = next(iter(entry["values"].items()))
        start.update_copy(name, value)
    if any(e["status"] == "done" for e in state["entries"]):
        store.write_json(_done_path(), state)
    history.log_run({"action": "profile-apply", "stage": "apply", "ok": not stop, "code": (stop or {}).get("code"),
                     "done": [e["n"] for e in state["entries"] if e["status"] == "done"]})
    return _summary(state, stop)


def approved_preview() -> dict:
    entries, meta, stopped = profile_apply_approved.load_approved()
    if stopped:
        return stopped
    if not entries:
        return {"ok": False, "code": "nothing_supported", "not_yet": meta["not_yet"],
                "summary": "no approved item can be written yet; nothing was written", "next": "give the user the texts to put in"}
    return preview(entries, meta)


def undo_preview() -> dict:
    """마지막 실행을 거꾸로 되돌리는 계획: 보여 주기만 하고 별도의 yes 로 실행"""
    done = store.read_json(_done_path(), None)
    rows = [e for e in (done or {}).get("entries", []) if e["status"] == "done"]
    entries = [e["undo"] for e in reversed(rows) if e.get("undo")]
    if not entries:
        return {"ok": False, "code": "nothing_to_undo", "summary": "nothing to undo", "next": None}
    by_hand = [e["n"] for e in rows if not e.get("undo")]
    meta = {"is_undo": True, **({"account": done["account"]} if done.get("account") else {})}
    return {**preview(entries, meta), **({"by_hand": by_hand} if by_hand else {})}


def apply_command(args) -> dict:
    """profile apply --plan F (preview) | --confirm CODE (run) | --resume [--resolve N:done|retry] | --undo (preview)"""
    if args.undo:
        if args.plan or args.confirm or args.resume:
            return {"ok": False, "code": "bad_args", "error": "--undo only previews; run it with --confirm",
                    "next": "profile apply --confirm CODE"}
        return undo_preview()
    if args.approved:
        if args.plan or args.confirm or args.resume:
            return {"ok": False, "code": "bad_args", "error": "--approved only previews; run it with --confirm",
                    "next": "profile apply --confirm CODE"}
        return approved_preview()
    if args.plan and (args.confirm or args.resume):
        return {"ok": False, "code": "bad_args", "error": "--plan only previews; run it with --confirm or --resume alone",
                "next": "profile apply --confirm CODE"}
    if args.plan:
        entries = load_plan(args.plan)
        if any(e["action"] in TEXT_ACTIONS for e in entries):
            return {"ok": False, "code": "not_approved", "summary": "headline and About are written only from the approved list",
                    "next": "profile apply --approved"}
        return preview(entries)
    return apply(args.confirm, args.resume, args.resolve, args.stop_after)

"""Pacing ledger, run log and what last worked on this computer. No post or comment text is written here."""
from __future__ import annotations

import json
import random
import statistics
import time

from linkedin_ops import limits, load_guard, paths, store
from linkedin_ops.timings import DAY_SECONDS

MAX_TIME_ROWS = 500
MAX_TIMES_BYTES = 200_000  # 넘으면 최근 MAX_TIME_ROWS 줄만 남김
# 하루 한도를 넘는 허락: 사용자 말 필수, 개수와 유효 시간은 limits 표
LIMIT_QUESTION = ("오늘 이 도구로 바꾼 횟수가 {count}번이라 하루 한도({limit}번)에 닿았어요. LinkedIn이 막은 것은 아니고, "
                  "짧은 시간에 많이 바꾸면 계정이 제한될 수 있어 이 도구가 정해 둔 한도예요. 이번 {what} 하나만 더 진행할까요?")


def _ledger_path():
    return store.work_folder() / "submits.json"


def submit_times(now: float | None = None) -> list[float]:
    """Final-button presses of the last 24 hours"""
    now = time.time() if now is None else now
    return [stamp for stamp in store.read_json(_ledger_path(), []) if now - stamp < DAY_SECONDS]


def _allowance_path():
    return store.work_folder() / "limit-allowance.json"


def allowed_changes(now: float | None = None) -> int:
    """사용자가 허락한 추가 변경 중 남은 횟수 (만료되면 0)"""
    now = time.time() if now is None else now
    allowance = store.read_json(_allowance_path(), {})
    return allowance.get("left", 0) if now < allowance.get("until", 0) else 0


def limit_command(args) -> dict:
    """하루 한도 상태 보기 / 사용자가 허락한 만큼만 더 열기"""
    if args.action == "allow":
        said = (args.said or "").strip()
        if not said:
            return {"ok": False, "code": "needs_yes", "error": "the user's own words are missing",
                    "next": "ask `ask_user` of daily_limit_reached; only after their yes: limit allow --said \"WHAT THEY SAID\""}
        if args.pages is not None:
            most_pages = store.limit_value("pages_per_yes")
            if not 1 <= args.pages <= most_pages:
                return {"ok": False, "code": "bad_args", "error": f"--pages is 1 to {most_pages}", "next": "allow only what the user named"}
            load_guard.allow_more(args.pages)
            log_run({"action": "limit-allow", "pages": args.pages, "said": said[:200]})
            return {"page_loads_left": load_guard.loads_left(), "next": "run the refused command again"}
        most_changes = store.limit_value("changes_per_yes")
        if not 1 <= args.count <= most_changes:
            return {"ok": False, "code": "bad_args", "error": f"--count is 1 to {most_changes}", "next": "allow only what the user named"}
        store.write_json(_allowance_path(), {"left": args.count, "until": time.time() + store.limit_value("yes_valid_minutes") * 60})
        log_run({"action": "limit-allow", "count": args.count, "said": said[:200]})
    return {"ok": True, "code": "ok", "count_24h": len(submit_times()), "daily_limit": store.settings()["daily_limit"],
            "allowed_changes": allowed_changes(), **limit_rows(), "next": "run the refused command again" if args.action == "allow" else None}


def limit_rows() -> dict:
    """Each limit: value now, how long, what comes back, allowed range, what was used; plus file problems"""
    states, problems = store.limit_states()
    used = {"daily_limit": len(submit_times()), "daily_page_loads": len(load_guard.loads_last_day())}
    rows = []
    for name, limit in limits.TABLE.items():
        state = states[name]
        row = {"name": name, "value": list(limits.bounds(limit, state["value"])) if limit.is_range else state["value"],
               "default": limit.default, "range": [limit.lowest, limit.highest], "meaning": limit.description}
        if state["until"]:
            row.update(until=state["until"], then=limit.default if state["before"] is None else state["before"])
        if name in used:
            row["used_24h"] = used[name]
        rows.append(row)
    return {"limits": rows, **({"problems": problems} if problems else {})}


def gap_after(settings: dict, previous: float) -> int:
    """The pause after one change, picked inside the range; the same previous change gives the same answer"""
    shortest, longest = settings.get("gap_range") or (settings["min_gap_seconds"],) * 2
    return random.Random(previous).randint(shortest, longest)


def pacing_refusal(settings: dict, is_local_site: bool, now: float | None = None) -> dict | None:
    """None when the final button may be pressed now"""
    now = time.time() if now is None else now
    if is_local_site:
        return None
    recent = submit_times(now)
    if len(recent) >= settings["daily_limit"] and not allowed_changes(now):
        return {"ok": False, "code": "daily_limit_reached", "count_24h": len(recent),
                "error": f"{len(recent)} actions in the last 24 hours (limit {settings['daily_limit']})",
                "ask_user": LIMIT_QUESTION.format(count=len(recent), limit=settings["daily_limit"], what="변경"),
                "next": "nothing was pressed. Ask `ask_user`; after their yes: limit allow --said \"WHAT THEY SAID\", then this command again. "
                        "Never allow it by yourself"}
    gap = gap_after(settings, max(recent)) if recent else 0
    wait = int(gap - (now - max(recent))) if recent else 0
    if wait > 0:
        return {"ok": False, "code": "too_soon", "wait_seconds": wait,
                "error": f"the previous action was less than {gap} seconds ago",
                "next": f"submit again after {wait} seconds"}
    return None


def record_submit(now: float | None = None) -> None:
    """Called before the click, so a crash during it still counts"""
    now = time.time() if now is None else now
    recent = submit_times(now)
    # 한도 안의 변경은 허락 횟수를 쓰지 않음
    if len(recent) >= store.settings()["daily_limit"] and allowed_changes(now):
        allowance = store.read_json(_allowance_path(), {})
        store.write_json(_allowance_path(), {**allowance, "left": allowance["left"] - 1})
    store.write_json(_ledger_path(), [*recent, now])


def log_run(entry: dict) -> None:
    folder = paths.work_dir("log")
    folder.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), **entry}, ensure_ascii=False)
    with open(folder / f"runs-{time.strftime('%Y-%m')}.jsonl", "a", encoding="utf-8") as stream:
        stream.write(line + "\n")


def _times_path():
    return paths.work_dir("log") / "times.jsonl"


def log_time(command: str, seconds: float, output_bytes: int, page_loads: int | None) -> None:
    """명령 하나의 시간, 출력 크기, 페이지 수 (내용은 남기지 않음)"""
    path = _times_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.stat().st_size > MAX_TIMES_BYTES:
        path.write_text("\n".join(path.read_text(encoding="utf-8").splitlines()[-MAX_TIME_ROWS:]) + "\n", encoding="utf-8")
    row = {"command": command, "seconds": seconds, "output_bytes": output_bytes, "page_loads": page_loads or 0}
    with open(path, "a", encoding="utf-8") as stream:  # 동시에 도는 명령의 줄이 지워지지 않게 덧붙임
        stream.write(json.dumps(row) + "\n")


def times() -> list[dict]:
    """명령별 횟수, 중앙값과 최댓값 (느린 순)"""
    groups: dict[str, list[dict]] = {}
    path = _times_path()
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        row = json.loads(line)
        groups.setdefault(row["command"], []).append(row)
    rows = [{"command": name, "runs": len(items), "median_seconds": round(statistics.median(i["seconds"] for i in items), 1),
             "max_seconds": max(i["seconds"] for i in items),
             "median_output_bytes": round(statistics.median(i["output_bytes"] for i in items))} for name, items in groups.items()]
    return sorted(rows, key=lambda row: -row["median_seconds"])


def recent_runs(limit: int = 20) -> list[dict]:
    folder = paths.work_dir("log")
    lines = []
    for path in sorted(folder.glob("runs-*.jsonl")):
        lines.extend(path.read_text(encoding="utf-8").splitlines())
    return [json.loads(line) for line in lines[-limit:] if line.strip()]


def _worked_path():
    return store.work_folder() / "worked.json"


def worked() -> dict:
    return store.read_json(_worked_path(), {})


def record_worked(action: str, stage: str, page_path: str, matched: dict) -> None:
    """Which address and labels matched, per action — the next session trusts these first"""
    data = worked()
    entry = data.get(action, {})
    entry.update({f"last_{stage}": time.strftime("%Y-%m-%d"), "page_path": page_path})
    entry.setdefault("matched", {}).update(matched)
    data[action] = entry
    store.write_json(_worked_path(), data)


def notes_path():
    return store.work_folder() / "notes.md"


def add_note(text: str) -> None:
    with open(notes_path(), "a", encoding="utf-8") as stream:
        stream.write(f"- {time.strftime('%Y-%m-%d')} {text.strip()}\n")


def notes() -> list[str]:
    try:
        return notes_path().read_text(encoding="utf-8").splitlines()[-20:]
    except FileNotFoundError:
        return []

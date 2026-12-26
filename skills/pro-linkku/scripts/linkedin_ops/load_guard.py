"""Load on the site: page loads counted per run and per day, a daily ceiling, and a one-day pause after a security check"""
from __future__ import annotations

import time

from linkedin_ops import store
from linkedin_ops.timings import DAY_SECONDS

PAUSE_AFTER_CHECK_SECONDS = DAY_SECONDS
LOADS_PER_STEP_MARGIN = 4  # one engine step loads at most this many pages; a capped run stops before passing its cap
WHAT_THE_USER_DOES = ("show the window with `browser shot`; the user answers LinkedIn's security check in the LinkedIn app "
                      "or at the computer; the tool does not answer it and does not retry. After the pause, `profile apply --resume` goes on from the saved plan")


def daily_ceiling() -> int:
    """Page loads per 24 hours across all runs (limits table: daily_page_loads)"""
    return store.limit_value("daily_page_loads")


def _loads_path():
    return store.work_folder() / "page-loads.json"


def _pause_path():
    return store.work_folder() / "paused-until.json"


def loads_last_day(now: float | None = None) -> list[float]:
    now = time.time() if now is None else now
    return [stamp for stamp in store.read_json(_loads_path(), []) if now - stamp < DAY_SECONDS]


def record_loads(count: int, now: float | None = None) -> None:
    now = time.time() if now is None else now
    if count > 0:
        store.write_json(_loads_path(), [*loads_last_day(now), *([now] * count)])


def _allowance_path():
    return store.work_folder() / "page-allowance.json"


def allow_more(count: int, now: float | None = None) -> None:
    """사용자가 허락한 만큼만, 정한 시간 동안 (보안 점검 뒤의 정지는 풀지 않음)"""
    now = time.time() if now is None else now
    store.write_json(_allowance_path(), {"ceiling": max(daily_ceiling(), len(loads_last_day(now))) + count, "until": now + store.limit_value("yes_valid_minutes") * 60})


def ceiling(now: float | None = None) -> int:
    now = time.time() if now is None else now
    allowance = store.read_json(_allowance_path(), {})
    return allowance["ceiling"] if now < allowance.get("until", 0) else daily_ceiling()


def loads_left(now: float | None = None) -> int:
    return max(0, ceiling(now) - len(loads_last_day(now)))


def loads_back_at(count: int, now: float | None = None) -> str:
    """count번을 다시 열 수 있게 되는 시각 (24시간 지난 기록부터 빠짐)"""
    stamps = sorted(loads_last_day(now))
    index = min(len(stamps), len(stamps) + count - daily_ceiling()) - 1
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(stamps[index] + DAY_SECONDS)) if index >= 0 else "now"


def _cleared_path():
    return store.work_folder() / "cleared-run.json"


def cleared_run() -> dict | None:
    """The one run the owner allowed after clearing a check: {"cap", "started"}"""
    return store.read_json(_cleared_path(), {}) or None


def start_cleared_run(cap: int, now: float | None = None) -> dict | None:
    """The owner cleared the check and said go: lift the pause for one capped run; None when allowed
    A check that happened during such a run cannot be lifted this way"""
    now = time.time() if now is None else now
    pause = store.read_json(_pause_path(), {})
    if pause.get("until", 0) > now and pause.get("is_liftable") is False:
        return refusal(now)
    store.write_json(_pause_path(), {})
    store.write_json(_cleared_path(), {"cap": cap, "started": now})
    return None


def set_cleared_cap(cap: int) -> None:
    run = cleared_run()
    if run:
        store.write_json(_cleared_path(), {**run, "cap": cap})


def end_cleared_run() -> None:
    store.write_json(_cleared_path(), {})


def cleared_run_loads(now: float | None = None) -> int:
    run = cleared_run()
    return len([stamp for stamp in loads_last_day(now) if stamp >= run["started"]]) if run else 0


def start_pause(now: float | None = None) -> None:
    now = time.time() if now is None else now
    store.write_json(_pause_path(), {"until": now + PAUSE_AFTER_CHECK_SECONDS, "is_liftable": cleared_run() is None})
    end_cleared_run()


def _hold_path():
    return store.work_folder() / "writes-held.json"


def is_paused(now: float | None = None) -> bool:
    now = time.time() if now is None else now
    return store.read_json(_pause_path(), {}).get("until", 0) > now


def stop_for_check(now: float | None = None) -> None:
    """점검 화면 발견: 하루 정지(진행 중이면 연장 안 함) > 로그인된 화면이 읽힐 때까지 쓰기 보류 (#290)"""
    now = time.time() if now is None else now
    if not is_paused(now):
        start_pause(now)
    store.write_json(_hold_path(), {"since": now})


def notice_parked_check() -> None:
    """창에 남아 있는 점검 화면: 처음 본 것만 정지, 이미 보류 중이면 다시 걸지 않음"""
    if not is_held():
        stop_for_check()


def is_held() -> bool:
    return bool(store.read_json(_hold_path(), {}))


def release_hold() -> None:
    if is_held():
        store.write_json(_hold_path(), {})


def held_refusal() -> dict:
    return {"ok": False, "code": "security_check_hold", "pressed": False,
            "error": "LinkedIn showed a security check; nothing is written until a signed-in page has been read",
            "next": "after the person answered the check, run `status`; write only when it answers signed in"}


def refusal(now: float | None = None, loads_now: int = 0) -> dict | None:
    """None when the site may be loaded now; otherwise the pause or ceiling with what the user does.
    loads_now: page loads of the run that is still going, not stored yet"""
    now = time.time() if now is None else now
    until = store.read_json(_pause_path(), {}).get("until", 0)
    if until > now:
        hours = round((until - now) / 3600, 1)
        return {"ok": False, "code": "paused_after_check", "wait_hours": hours, "pressed": False,
                "error": f"LinkedIn showed a security check; the tool stays off the site for {hours} more hours",
                "next": WHAT_THE_USER_DOES}
    run = cleared_run()
    if run and cleared_run_loads(now) + loads_now + LOADS_PER_STEP_MARGIN > run["cap"]:
        return {"ok": False, "code": "run_cap_reached", "page_loads_run": cleared_run_loads(now), "pressed": False,
                "error": f"the run used {cleared_run_loads(now)} page loads (cap {run['cap']})",
                "next": "stop; report what is left to clean up"}
    used = len(loads_last_day(now)) + loads_now
    if used >= ceiling(now):
        return {"ok": False, "code": "page_load_ceiling", "page_loads_24h": used, "pressed": False,
                "error": f"{used} page loads in the last 24 hours (ceiling {ceiling(now)})",
                "ask_user": f"오늘 링크드인 페이지를 {used}번 열어 이 도구가 정한 제한에 닿았습니다. 몇 번 더 열까요?",
                "next": "after their yes: limit allow --pages N --said \"WHAT THEY SAID\"; else stop for today, `profile apply --resume` goes on tomorrow"}
    return None


def count_navigations(page):
    """Counter of main-frame document loads on this page; call it after the run"""
    counter = {"loads": 0}

    def on_request(request) -> None:
        if request.is_navigation_request() and request.frame.parent_frame is None:
            counter["loads"] += 1

    page.context.on("request", on_request)
    return counter, lambda: page.context.remove_listener("request", on_request)

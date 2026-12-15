"""Load on the site: page loads counted per run and per day, a daily ceiling, and a one-day pause after a security check"""
from __future__ import annotations

import time

from linkedin_ops import store

DAY_SECONDS = 86400
DAILY_PAGE_LOAD_CEILING = 150  # page loads per 24 hours across all runs (a person opens far more)
PAUSE_AFTER_CHECK_SECONDS = DAY_SECONDS
WHAT_THE_USER_DOES = ("open the browser window yourself and answer LinkedIn's security check; the tool does not touch it "
                      "and does not retry. After the pause, `profile apply --resume` goes on from the saved plan")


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


def start_pause(now: float | None = None) -> None:
    now = time.time() if now is None else now
    store.write_json(_pause_path(), {"until": now + PAUSE_AFTER_CHECK_SECONDS})


def refusal(now: float | None = None) -> dict | None:
    """None when the site may be loaded now; otherwise the pause or ceiling with what the user does"""
    now = time.time() if now is None else now
    until = store.read_json(_pause_path(), {}).get("until", 0)
    if until > now:
        hours = round((until - now) / 3600, 1)
        return {"ok": False, "code": "paused_after_check", "wait_hours": hours, "pressed": False,
                "error": f"LinkedIn showed a security check; the tool stays off the site for {hours} more hours",
                "next": WHAT_THE_USER_DOES}
    used = len(loads_last_day(now))
    if used >= DAILY_PAGE_LOAD_CEILING:
        return {"ok": False, "code": "page_load_ceiling", "page_loads_24h": used, "pressed": False,
                "error": f"{used} page loads in the last 24 hours (ceiling {DAILY_PAGE_LOAD_CEILING})",
                "next": "stop for today; `profile apply --resume` goes on tomorrow"}
    return None


def count_navigations(page):
    """Counter of main-frame document loads on this page; call it after the run"""
    counter = {"loads": 0}

    def on_request(request) -> None:
        if request.is_navigation_request() and request.frame.parent_frame is None:
            counter["loads"] += 1

    page.context.on("request", on_request)
    return counter, lambda: page.context.remove_listener("request", on_request)

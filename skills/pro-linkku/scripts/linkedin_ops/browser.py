"""Run the page scripts in the open window"""
from __future__ import annotations

import json
from pathlib import Path

from linkedin_ops import chrome, load_guard, recipes, security_check, signin, store
from linkedin_ops.chrome import BrowserError  # noqa: F401 — the error other modules catch
from linkedin_ops.timings import PAGE_DEFAULT_TIMEOUT_MILLISECONDS

ENGINE_RUN_TIMEOUT_SECONDS = 120  # 화면 스크립트 한 번의 기본 상한
ENGINE_PATHS = [Path(__file__).with_name(name) for name in (
    "timings.py", "screen_words.py", "page_engine.py", "page_find.py", "page_comments.py", "page_confirm.py", "page_reads.py", "page_owned.py", "page_account.py", "page_realtest.py",
    "page_account_guard.py", "page_session.py", "page_form_fields.py", "page_form.py", "page_form_route.py", "page_form_picture.py", "page_form_save.py",
    "page_form_enter.py", "page_text.py", "page_set.py", "page_view.py")]
FORM_MODE_PREFIX = "form-"
WRITE_MODES = ("fill", "submit")
READ_MODES = ("read", "view", "collect")


def _engine() -> dict:
    source = "\n".join(path.read_text(encoding="utf-8").replace("from __future__ import annotations", "")
                       for path in ENGINE_PATHS)
    space: dict = {"__name__": "linkedin_page_engine"}
    exec(compile("from __future__ import annotations\n" + source, "page_engine", "exec"), space)  # noqa: S102
    return space


def launch(arguments: list[str]) -> dict:
    """`close` is the only window command the other modules ask for by name"""
    if arguments[0] == "close":
        was_open = chrome.close()
        return {"ok": True, "summary": "Closed the browser" if was_open else "no window was open"}
    raise BrowserError("bad_input", f"unknown window command {arguments[0]}")


def open_window(url_path: str) -> dict:
    chrome.start()
    with chrome.playwright_session() as playwright:
        page = chrome.current_page(chrome.connect(playwright))
        page.goto(recipes.base_url() + url_path, wait_until="domcontentloaded")
        page.bring_to_front()
        if security_check.has_robot_check(page):
            load_guard.stop_for_check()
            return signin.security_check_answer()
    return {"ok": True}


def sign_in(wait_seconds: int | None = None) -> dict:
    chrome.start()
    with chrome.playwright_session() as playwright:
        return signin.run(chrome.current_page(chrome.connect(playwright)), recipes.base_url(), wait_seconds)


def _member_check_path():
    return store.work_folder() / "member-check.json"


def run_engine(plan: dict, timeout: int = ENGINE_RUN_TIMEOUT_SECONDS) -> dict:
    """The window opens by itself; an expired session signs in again when a stored method allows it.
    Every run counts its page loads (result.page_loads); a pause after a check or the daily ceiling stops it first"""
    plan = {**plan, "base": recipes.base_url()}
    if plan["mode"] != "status":
        refused = load_guard.refusal()
        if refused:
            return refused
    else:
        plan["may_load"] = load_guard.refusal() is None
    if (plan["mode"] in WRITE_MODES or plan["mode"].startswith(FORM_MODE_PREFIX)) and load_guard.is_held():
        return load_guard.held_refusal()
    chrome.start()
    with chrome.playwright_session() as playwright:
        page = chrome.current_page(chrome.connect(playwright))
        page.set_default_timeout(PAGE_DEFAULT_TIMEOUT_MILLISECONDS)
        engine = _engine()
        run = engine["run_form" if plan["mode"].startswith(FORM_MODE_PREFIX) else "run"]
        is_capped = load_guard.cleared_run() is not None
        if is_capped and plan["mode"] in ("fill", "form-open", "form-set", "form-remove"):
            plan["member_check"] = store.read_json(_member_check_path(), {})
        counter, stop_counting = load_guard.count_navigations(page)
        plan["load_refusal"] = lambda: load_guard.refusal(loads_now=counter["loads"])  # (긴 작업이 도중에 상한을 넘지 않게)
        try:
            result = run(page, plan)
            if result.get("code") == "not_logged_in" and plan["mode"] != "submit" and plan.get("is_signin_allowed", True):
                signed = signin.run(page, plan["base"], wait_seconds=0)  # a read never waits for a person
                if not signed.get("is_logged_in"):
                    return {**signed, "ok": False, "pressed": False, "page_loads": counter["loads"]}
                result = run(page, plan)
        finally:
            stop_counting()
            load_guard.record_loads(counter["loads"])
            if plan.get("member_check"):
                store.write_json(_member_check_path(), plan["member_check"])
    if result.get("code") == "protection_check" or result.get("is_security_check"):  # (성공·실패 공통) one day off the site, nothing retried
        if result.get("is_security_check"):
            load_guard.notice_parked_check()
        else:
            load_guard.stop_for_check()
        result = {**result, "next": load_guard.WHAT_THE_USER_DOES, "ask_user": signin.ASK_USER["protection_check"]}
    elif result.get("ok") and (plan["mode"] in READ_MODES or result.get("is_logged_in")):  # 로그인된 화면 확인 > 쓰기 보류 해제
        load_guard.release_hold()
    return {**result, "page_loads": counter["loads"]}

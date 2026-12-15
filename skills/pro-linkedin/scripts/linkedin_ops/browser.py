"""Run the page scripts in the open window"""
from __future__ import annotations

import json
from pathlib import Path

from linkedin_ops import chrome, recipes, signin
from linkedin_ops.chrome import BrowserError  # noqa: F401 — the error other modules catch

ENGINE_PATHS = [Path(__file__).with_name(name) for name in (
    "page_engine.py", "page_comments.py", "page_confirm.py", "page_reads.py", "page_owned.py", "page_account.py", "page_realtest.py",
    "page_account_guard.py")]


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
    return {"ok": True}


def sign_in(wait_seconds: int = signin.DEFAULT_WAIT_SECONDS) -> dict:
    chrome.start()
    with chrome.playwright_session() as playwright:
        return signin.run(chrome.current_page(chrome.connect(playwright)), recipes.base_url(), wait_seconds)


def run_engine(plan: dict, timeout: int = 120) -> dict:
    """The window opens by itself; an expired session signs in again when a stored method allows it"""
    plan = {**plan, "base": recipes.base_url()}
    chrome.start()
    with chrome.playwright_session() as playwright:
        page = chrome.current_page(chrome.connect(playwright))
        page.set_default_timeout(30_000)
        engine = _engine()
        result = engine["run"](page, plan)
        if result.get("code") == "not_logged_in" and plan["mode"] != "submit":
            signed = signin.run(page, plan["base"], wait_seconds=0)  # a read never waits for a person
            if not signed.get("is_logged_in"):
                return {**signed, "ok": False, "pressed": False}
            result = engine["run"](page, plan)
    return result

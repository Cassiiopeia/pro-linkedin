#!/usr/bin/env python3
"""The whole real-account test in one run, after the owner cleared a check and said go.

  <home>/venv/bin/python tools/real_run.py --home <home> --port N --identity-home ~/.pro-linkku-<test account> \
      --params run.json --go

The account is proven first: the signed-in member must be the one saved in --identity-home (the TEST account), and every
write is guarded against that name, so nothing can land on another profile. No name is written to any output.

Order: a) delete the leftover entry  b) baseline > one `profile apply` (forced stop + resume) > undo by id > compare
       c) share-with-network read as off before each save  d) look-only learning, only while loads are within the cap
Every result is saved before the next step; page loads are capped; any security check stops everything.
params: {"leftover": {"id", "school"} | null, "tag": "pro-linkku test", "learn": true}
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkku" / "scripts"))
from linkedin_ops import (browser, chrome, commands, history, load_guard, profile_apply, realtest, recipes,  # noqa: E402
                          store)

RUN_CAP = 60          # page loads of steps a-c
LEARN_EXTRA = 8       # extra loads for the look-only step (profile + three edit windows)
PRESSES_NEEDED = 9    # leftover delete + 4 entries + 4 undos
STOP_AFTER = 2        # the planned stop inside `profile apply`
APPLY_BUDGET = 36     # loads of plan + undo
COMPARE_LOADS = 6     # loads of the last comparison; nothing is created unless it fits under the cap too
BLOCKED_PATHS = ("/checkpoint", "/login", "/authwall", "/uas/")
# 학습 대상: 이름 > 프로필 화면의 링크 주소에 든 조각
LEARN_LINKS = {"headline": ("/edit/forms/intro", "/edit/intro"), "about": ("/edit/forms/summary", "/edit/about"),
               "featured": ("/details/featured",)}
FIELDS_SCRIPT = """() => [...document.querySelectorAll('input,textarea,select,[role=textbox],button,label')]
  .filter(n => n.offsetParent !== null)
  .map(n => ({tag: n.tagName.toLowerCase(), text: (n.getAttribute('aria-label') || (n.labels && n.labels[0] && n.labels[0].innerText)
    || n.getAttribute('placeholder') || n.innerText || '').trim().slice(0, 80), max: n.getAttribute('maxlength')}))
  .filter(f => f.text).slice(0, 60)"""


class Stop(Exception):
    pass


def identity_of(home: str) -> str:
    """The test account's saved name, read from its own home"""
    previous = os.environ.get("PRO_LINKKU_HOME")
    os.environ["PRO_LINKKU_HOME"] = str(Path(home).expanduser())
    try:
        return store.settings()["expected_account"].strip().lower()
    finally:
        if previous is None:
            del os.environ["PRO_LINKKU_HOME"]
        else:
            os.environ["PRO_LINKKU_HOME"] = previous


def guard_writes_with(identity: str) -> None:
    """For this process every write compares the signed-in member with the test account, whatever this home has saved"""
    read_settings = store.settings
    store.settings = lambda: {**read_settings(), "expected_account": identity}


def presses_last_day(identity_home: str) -> int:
    """Presses of this home and of the account's own home: switching homes does not reset the daily limit"""
    times = set(history.submit_times())
    previous = os.environ.get("PRO_LINKKU_HOME")
    os.environ["PRO_LINKKU_HOME"] = str(Path(identity_home).expanduser())
    try:
        times |= set(history.submit_times())
    finally:
        if previous is None:
            del os.environ["PRO_LINKKU_HOME"]
        else:
            os.environ["PRO_LINKKU_HOME"] = previous
    return len(times)


class Run:
    def __init__(self, params: dict, identity: str):
        self.params, self.tag, self.identity = params, params.get("tag", "pro-linkku test"), identity
        self.folder = store.work_folder() / "real-run" / time.strftime("%Y%m%d-%H%M%S")
        self.folder.mkdir(parents=True)
        self.state: dict = {"rows": [], "result": "running"}

    def count_loads(self) -> None:
        if load_guard.cleared_run():
            self.state["page_loads"] = load_guard.cleared_run_loads()

    def save(self) -> None:
        self.count_loads()
        store.write_json(self.folder / "state.json", self.state)
        lines = ["| function | real result | seconds | loads | proof picture (masked) | cleaned up |", "|---|---|---|---|---|---|"]
        lines += [f"| {r['function']} | {r['result']} | {r.get('seconds', '-')} | {r.get('loads', '-')} | "
                  f"{', '.join(Path(s).name for s in r.get('shots') or [] if s) or '-'} | {r.get('cleaned', '-')} |"
                  for r in self.state["rows"]]
        (self.folder / "table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def row(self, function: str, result: str, **more) -> dict:
        row = {"function": function, "result": result, "loads_so_far": load_guard.cleared_run_loads(), **more}
        row["shots"] = [self.keep(shot) for shot in row.get("shots") or [] if shot]
        self.state["rows"].append(row)
        self.save()
        return row

    def keep(self, shot: str) -> str:
        source = Path(shot)
        if not source.is_file():
            return ""
        target = self.folder / source.name
        target.write_bytes(source.read_bytes())
        return str(target)

    def require(self, result: dict, what: str) -> dict:
        if not result.get("ok", True):
            self.state["stopped_at"] = {"step": what, "code": result.get("code")}  # codes only: errors can name the account
            raise Stop(f"{what}: {result.get('code')}")
        return result

    def one(self, function: str, entry: dict) -> dict:
        """One guarded prepare > fill > submit, timed; the pace gap is waited out inside"""
        started = time.time()
        failed = profile_apply._run_entry(entry)
        row = self.row(function, "done, proven on the page" if not failed else f"stopped: {failed.get('code')}",
                       seconds=round(time.time() - started, 1), loads=entry.get("page_loads", 0), shots=entry.get("shots"))
        if failed:
            self.require(failed, function)
        return row

    def education(self) -> dict:
        result = self.require(commands.read_command(argparse.Namespace(what="education", url=None, limit=20)), "read education")
        return {row["id"]: realtest._hash(row["text"]) for row in result["entries"]}

    def snapshot(self, name: str, composer: dict | None = None) -> dict:
        # 확인된 계정 이름의 주소로 바로: /in/me/ 는 한 번 더 넘어감
        base = self.require(realtest.snapshot(composer, f"/in/{self.identity}/"), name)
        base["entries"]["education"] = self.education()
        return base

    def plan(self) -> list[dict]:
        tag = self.tag
        return [
            {"action": "post", "values": {"text": f"{tag} post, connections only, deleted right after",
                                          "visibility": "connections", "comments": "connections"}},
            {"action": "award-add", "values": {"title": f"{tag} award", "issuer": "Test Issuer", "month": "12", "year": "2026"}},
            {"action": "cert-add", "values": {"name": f"{tag} certificate", "organization": "Test Issuer", "month": "3", "year": "2026"}},
            {"action": "education-add", "values": {"school": f"{tag} school", "degree": "Test degree", "start_year": "2018",
                                                   "end_year": "2022"}}]

    def apply_and_undo(self, before: dict) -> None:
        used = load_guard.cleared_run_loads()
        needed = APPLY_BUDGET + COMPARE_LOADS
        # 만들고 못 지우거나 비교를 못 하는 상황 방지 (마지막 읽기도 여유분을 남겨야 열림)
        if used + needed > RUN_CAP - load_guard.LOADS_PER_STEP_MARGIN + 1:
            self.require({"ok": False, "code": "not_enough_loads", "error": f"{used} loads used, {needed} more needed"}, "plan")
        preview = self.require(profile_apply.preview(self.plan()), "plan preview")
        self.state["plan_code"] = preview["confirm_code"]
        self.known_ids(before)
        first = profile_apply.apply(preview["confirm_code"], False, None, STOP_AFTER)
        self.row("profile apply: planned stop", "stopped after entry 2" if first["code"] == "forced_stop" else first["code"],
                 seconds=first["seconds"], loads=first["page_loads"])
        if first["code"] != "forced_stop":
            self.require(first, "profile apply")
        done = profile_apply.apply(None, True, None)
        self.state["apply"] = {key: value for key, value in done.items() if key != "error"}
        self.row("profile apply: resume", done["summary"], seconds=done["seconds"], loads=done["page_loads"])
        for entry in done["entries"]:
            switches = entry.get("switches") or {}
            result = ("added" if entry["status"] == "done" else entry["status"]) + (", read back" if entry.get("is_read_back") else "") \
                + "".join(f", {name} switch {value} before save" for name, value in switches.items())
            self.row(entry["action"], result, seconds=entry.get("seconds"), loads=entry.get("page_loads"), shots=entry.get("shots"),
                     cleaned="not yet" if entry.get("undo") else "nothing to clean")
        # (확인·상한이 아니면) 만든 것은 되돌림
        if done.get("code") in profile_apply.NO_READ_BACK_CODES:
            self.require(done, "profile apply")
        for entry in reversed([e for e in done["entries"] if e.get("undo")]):
            self.one(f"undo {entry['action']}", {"action": entry["undo"]["action"], "values": entry["undo"]["values"]})
            for row in self.state["rows"]:
                if row["function"] == entry["action"]:
                    row["cleaned"] = "yes, by id"
            self.save()
        self.require(done, "profile apply")

    def known_ids(self, before: dict) -> None:
        """The baseline just listed what is there: the plan does not read each list again before adding"""
        path = profile_apply._state_path()
        state = store.read_json(path, {})
        for entry in state["entries"]:
            kind = profile_apply.ENTRY_KINDS[entry["action"]][0]
            entry["ids_before"] = list(before["posts"] if kind == "posts" else before["entries"][kind])
        store.write_json(path, state)

    def compare(self, before: dict) -> None:
        started = time.time()
        restored = self.require(realtest._read("composer", realtest.COMPOSER_URL, **realtest._composer_plan(before["composer"])), "restore audience")
        now = self.snapshot("final snapshot", restored)
        rows = realtest.differences(before, now)
        self.state["differences"] = rows
        self.row("compare with the baseline", "identical" if not rows else "differs: " + "; ".join(rows), seconds=round(time.time() - started, 1))

    def learn(self) -> None:
        """Look only: follow the profile's own edit links, record fields and limits, press nothing"""
        used = load_guard.cleared_run_loads()
        if used > RUN_CAP:
            return self.row("learn featured, headline, about", f"skipped: {used} loads already")
        load_guard.set_cleared_cap(used + LEARN_EXTRA + load_guard.LOADS_PER_STEP_MARGIN)
        engine, base = browser._engine(), recipes.base_url()
        with chrome.playwright_session() as playwright:
            page = chrome.current_page(chrome.connect(playwright))
            counter, stop_counting = load_guard.count_navigations(page)
            recorded = 0

            def visit(url: str) -> None:
                nonlocal recorded
                self.require(load_guard.refusal() or {}, "learn")
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_timeout(3000)
                load_guard.record_loads(counter["loads"] - recorded)
                recorded = counter["loads"]
                if urlsplit(page.url).path.startswith(BLOCKED_PATHS):
                    load_guard.start_pause()
                    self.require({"ok": False, "code": "protection_check"}, "learn")

            try:
                visit(base + "/in/me/")
                links = page.eval_on_selector_all("a[href]", "links => links.map(a => a.href)")
                for name, parts in LEARN_LINKS.items():
                    url = next((link for link in links if any(part in link for part in parts)), None)
                    if not url:
                        self.row(f"learn {name} (look only)", "no edit link found on the profile")
                        continue
                    started, before = time.time(), counter["loads"]
                    visit(url)
                    fields = page.evaluate(FIELDS_SCRIPT)
                    store.write_json(self.folder / f"learn-{name}.json", {"path": urlsplit(page.url).path, "fields": fields})
                    shot = engine["screenshot"](page, {"screenshot": str(self.folder / f"learn-{name}.png"),
                                                       "mask_words": commands._mask_words() or []})
                    self.row(f"learn {name} (look only)", f"{len(fields)} fields recorded, nothing pressed",
                             seconds=round(time.time() - started, 1), loads=counter["loads"] - before, shots=[shot],
                             cleaned="nothing was saved")
            finally:
                stop_counting()

    def go(self) -> None:
        # 계정 확인이 첫 단계: 프로필 주소를 열어 읽으므로 로그인 여부도 같이 확인됨
        proof = self.require(browser.run_engine({"mode": "member", "is_signin_allowed": False}), "account proof")
        if not proof.get("member"):
            self.require({"ok": False, "code": "not_signed_in"}, "account proof")
        if proof["member"] != self.identity:  # (첫 쓰기 전) 테스트 계정이 아니면 아무것도 하지 않음
            self.require({"ok": False, "code": "not_the_test_account"}, "account proof")
        self.row("account proof", "the signed-in member is the saved test account")
        leftover = self.params.get("leftover")
        if leftover:
            row = self.one("delete leftover education", {"action": "education-delete", "values": leftover})
        before = self.snapshot("baseline")
        if leftover:  # the baseline read is also its read-back
            is_gone = leftover["id"] not in before["entries"]["education"]
            row["cleaned"] = "yes, read back" if is_gone else "NO, still listed"
        store.write_json(self.folder / "baseline.json", before)
        self.row("baseline", f"{len(before['posts'])} posts, {len(before['sections'])} sections, "
                             f"{len(before['entries']['education'])} education")
        self.apply_and_undo(before)
        self.compare(before)
        if self.params.get("learn", True):
            self.learn()


def preflight(is_go: bool, identity: str, identity_home: str, port: int | None) -> str | None:
    """Why the run must not start; nothing is loaded from the site here"""
    settings = store.settings()
    if settings["signin_method"] != "manual":
        return "signin_method must be manual: the run never signs in by itself"
    if not identity:
        return "the identity home has no saved test account"
    if recipes.is_local_site():
        return None
    if not is_go:
        return "real site: start with --go, only after the owner cleared the check and the lead wrote GO"
    address = chrome.endpoint()
    if not address:
        return "the browser window of this home is not open"
    if port is None or not address.endswith(f":{port}"):
        return "--port does not match the window of this home"
    with urllib.request.urlopen(address + "/json/list", timeout=5) as reply:  # local only: the window is not touched
        pages = [item["url"] for item in json.load(reply) if item.get("type") == "page"]
    if any(urlsplit(url).path.startswith(BLOCKED_PATHS) for url in pages):
        return "the window still shows a check or sign-in page; only the owner answers it"
    used = presses_last_day(identity_home)
    if used + PRESSES_NEEDED > settings["daily_limit"]:
        return f"daily_limit: {used} presses in the last 24 hours, {PRESSES_NEEDED} more needed, limit {settings['daily_limit']}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--params", required=True)
    parser.add_argument("--go", action="store_true")
    parser.add_argument("--home", help="home folder of the browser to run in (else PRO_LINKKU_HOME)")
    parser.add_argument("--port", type=int, help="the window's port; must match the home's window")
    parser.add_argument("--identity-home", required=True, help="home whose saved account is the TEST account")
    args = parser.parse_args()
    if args.home:
        os.environ["PRO_LINKKU_HOME"] = str(Path(args.home).expanduser())
    identity = identity_of(args.identity_home)
    params = json.loads(Path(args.params).expanduser().read_text(encoding="utf-8"))
    blocked = preflight(args.go, identity, args.identity_home, args.port) or (load_guard.start_cleared_run(RUN_CAP) or {}).get("error")
    if blocked:
        print(json.dumps({"ok": False, "code": "not_started", "summary": blocked}, ensure_ascii=False))
        return 1
    guard_writes_with(identity)
    run = Run(params, identity)
    try:
        run.go()
        run.state["result"] = "ok" if not run.state.get("differences") else "differs"
    except (Stop, chrome.BrowserError) as error:
        run.state["result"] = f"stopped: {error}"
    except Exception as error:  # (예상 밖) 결과를 남기고 멈춤
        run.state["result"] = f"failed: {type(error).__name__}: {str(error)[:300]}"
    finally:
        run.count_loads()
        run.state["left_on_the_account"] = [r["function"] for r in run.state["rows"] if r.get("cleaned") in ("not yet", "NO, still listed")]
        load_guard.end_cleared_run()
        run.save()
    print(json.dumps({"ok": run.state["result"] == "ok", "summary": run.state["result"], "page_loads": run.state.get("page_loads"),
                      "left_on_the_account": run.state["left_on_the_account"], "folder": str(run.folder),
                      "rows": run.state["rows"]}, ensure_ascii=False))
    return 0 if run.state["result"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())

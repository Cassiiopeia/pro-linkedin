"""form plan | run | remove: a list of entries for one section, one yes for the whole list, entered one by one.
After a stop the same `form run` goes on; an entry whose save was not proven is looked up first, never saved again blindly"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from linkedin_ops import browser, form_session, history, paths, realtest, recipes, store

ENTRY_SECONDS = 420  # 한 항목에 드는 시간의 상한: 이 안에는 다른 실행이 끼어들지 않음
WAIT_STEP_SECONDS = 5
CARD_NAMES = {"link": "url"}  # 카드 파일의 이름 > 칸의 이름
STOP_FOR_NOW = ("protection_check", "paused_after_check", "page_load_ceiling", "run_cap_reached", "daily_limit_reached")
DONE = ("saved", "already_there")


def _path(section: str) -> Path:
    return paths.work_dir("form", f"list-{section}.json")


def _section(name: str) -> dict:
    data = form_session.sections()["sections"]
    lists = [key for key, value in data.items() if "roles" in value]
    if name not in lists:
        raise store.SettingError(f"form plan works for: {', '.join(lists)}")
    return data[name]


def _entries(section: dict, rows: list) -> tuple[list[dict], list[str]]:
    """(values by role, what is wrong with them); files become checked absolute paths"""
    entries, problems = [], []
    for number, row in enumerate(rows, 1):
        row = {section["main_role"]: row} if isinstance(row, str) else row
        values = {CARD_NAMES.get(name, name): value for name, value in row.items() if value not in (None, "") and not name.endswith("_hash")}
        unknown = [name for name in values if name not in section["roles"] and name != "picture"]
        if unknown:
            problems.append(f"{number}: unknown {', '.join(unknown)}; known: {', '.join(section['roles'])}, picture")
        if not values.get(section["main_role"]):
            problems.append(f"{number}: {section['main_role']} is missing")
        if values.get("picture"):
            values["picture"] = form_session.file_record(values["picture"])["path"]
        entries.append(values)
    titles = [entry.get(section["main_role"]) for entry in entries]
    problems += [f"{title!r} is in the list twice" for title in dict.fromkeys(titles) if titles.count(title) > 1]
    return entries, problems


def _code(section: str, entries: list[dict]) -> str:
    content = json.dumps([store.settings()["expected_account"], section, entries, _picture_hashes(entries)], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(content.encode()).hexdigest()[:form_session.CODE_LENGTH]


def _picture_hashes(entries: list[dict]) -> list[str | None]:
    return [hashlib.sha256(Path(e["picture"]).read_bytes()).hexdigest() if e.get("picture") else None for e in entries]


def _new_state(section: str, code: str, entries: list[dict]) -> dict:
    return {"section": section, "code": code, "alive_until": 0, "pictures": _picture_hashes(entries),
            "entries": [{"n": n, "values": values, "status": "pending"} for n, values in enumerate(entries, 1)]}


def plan(name: str, source: str | None) -> dict:
    """The list as it will be entered, and its code. Nothing is opened"""
    section = _section(name)
    raw = form_session.read_json_input(source)
    rows = raw if isinstance(raw, list) else raw.get("entries") or raw.get("cards") or []
    entries, problems = _entries(section, rows)
    if problems or not entries:
        return {"ok": False, "code": "bad_plan", "problems": problems or ["the list is empty"], "error": "the list cannot be entered as it is",
                "next": "fix it and run form plan again; nothing was opened"}
    code = _code(name, entries)
    store.write_json(_path(name), _new_state(name, code, entries))
    return {"entries": [{"n": n, **values} for n, values in enumerate(entries, 1)], "confirm_code": code,
            "summary": f"{len(entries)} entries for {section['title']}, in this order on the profile; nothing is entered",
            "next": f"show every entry in full, ask once for the whole list; after the yes: form run {name} --confirm {code} (in the background)"}


def _approved_featured(confirm: str | None) -> dict | None:
    """The row the user approved as a picture (`featured preview`), when there is one for this code"""
    try:
        from linkedin_ops import featured_plan
    except ImportError:
        return None
    data, why = featured_plan.load()
    if not data or data["code"] != confirm:
        return {"refused": why} if why and confirm else None
    entries, problems = _entries(_section("featured"), data["cards"])
    return {"refused": "; ".join(problems)} if problems else _new_state("featured", data["code"], entries)


def _load(name: str, confirm: str | None) -> tuple[dict | None, dict | None]:
    saved = store.read_json(_path(name), None)
    if not (saved and saved["code"] == confirm) and name == "featured":
        approved = _approved_featured(confirm)
        if approved and approved.get("refused"):
            return None, {"ok": False, "code": "not_approved", "error": approved["refused"], "next": "show the row again and ask"}
        saved = approved or saved
    if not saved or saved["code"] != confirm:
        return None, {"ok": False, "code": "confirm_mismatch", "error": "the code is not the one of the list the user saw", "next": f"form plan {name} --values FILE"}
    if saved["pictures"] != _picture_hashes([entry["values"] for entry in saved["entries"]]):
        return None, {"ok": False, "code": "plan_changed", "error": "a picture changed after the yes; nothing was entered", "next": "form plan again, show it and ask"}
    return saved, None


def _ways() -> dict:
    return store.read_json(paths.work_dir("form", "ways.json"), {})


def _learn(name: str, **found) -> None:
    ways = _ways()
    ways[name] = {**ways.get(name, {}), **{key: value for key, value in found.items() if value}}
    store.write_json(paths.work_dir("form", "ways.json"), ways)


def _wait_for_pace(state: dict) -> dict | None:
    """Real site: wait out the gap between two saves, showing that this run is alive"""
    while True:
        refusal = history.pacing_refusal(store.settings(), recipes.is_local_site())
        if not refusal or refusal["code"] != "too_soon":
            return refusal
        state["alive_until"] = time.time() + WAIT_STEP_SECONDS * 4
        store.write_json(_path(state["section"]), state)
        time.sleep(min(refusal["wait_seconds"] + 1, WAIT_STEP_SECONDS))


def _enter(state: dict, entry: dict, names: dict) -> dict:
    name = state["section"]
    session = {"id": f"{state['code']}-{entry['n']}", "section": name}
    keep = lambda: store.write_json(_path(name), state)  # noqa: E731
    was_unknown = entry["status"] == "unknown"
    state["alive_until"] = time.time() + ENTRY_SECONDS
    keep()

    def before_press() -> None:
        entry["status"] = "unknown"
        keep()

    if was_unknown:  # (지난번 저장이 증명되지 않음: 목록에 있는지만 봄)
        found = form_session.run_plan(form_session.engine_plan(session, "form-enter", values=entry["values"], names=names, is_only_look=True,
                                                               list_way=_ways().get(name, {}).get("list_way")))
    else:
        found = form_session.run_plan(form_session.engine_plan(session, "form-enter", values=entry["values"], names=names, before_press=before_press,
                                                               list_way=_ways().get(name, {}).get("list_way")))
    form_session.log(session, "enter", found)
    _learn(name, list_way=found.get("list_way"))
    if found.get("outcome") == "already_there":
        entry["status"] = "saved" if was_unknown else "already_there"
        return {"ok": True}
    if found.get("pressed") and found.get("outcome") != "complained" and not recipes.is_local_site():
        history.record_submit()
    if found.get("is_read_back"):
        entry.update(status="saved", proof=found["proof"], entry_id=found.get("entry_id"))
        state["lines"] = found.get("lines")
        return {"ok": True}
    if found.get("outcome") == "complained":
        entry["status"] = "pending"
        return {"ok": False, "code": "not_saved_yet", "error": "LinkedIn did not accept this entry; nothing was saved", "complaints": found["complaints"],
                "fields": found.get("fields"), "next": "change the entry, form plan, show it and ask"}
    if found.get("ok") or found.get("pressed"):
        return {"ok": False, "code": found.get("code") or "result_unknown", "error": "the save of this entry is not seen on the list",
                "next": found.get("next") or "the same form run looks for it first; nothing is saved twice"}
    return found


def _shown_order(state: dict, section: dict) -> list[int]:
    """Numbers of the list's entries in the order the page shows them"""
    lines = state.get("lines") or []
    places = {entry["n"]: lines.index(title) for entry in state["entries"] if (title := _title(entry, section)) in lines}
    return sorted(places, key=places.get)


def _title(entry: dict, section: dict) -> str:
    return " ".join(str(entry["values"][section["main_role"]]).split())


def run(name: str, confirm: str | None, names: dict | None = None, retry: int | None = None) -> dict:
    section = _section(name)
    state, refused = _load(name, confirm)
    refused = refused or realtest.refusal_for({"action": f"form-{name}", "values": {}})
    if refused:
        return refused
    if state["alive_until"] > time.time():
        return {"ok": False, "code": "still_running", "wait_seconds": int(state["alive_until"] - time.time()) + 1,
                "error": "this list is being entered right now", "next": "wait, then the same command"}
    for entry in state["entries"]:
        if entry["n"] == retry and entry["status"] == "unknown":
            entry["status"] = "pending"
    order = _ways().get(name, {}).get("order") or section.get("order")
    todo = [entry for entry in (reversed(state["entries"]) if order == "newest_first" else state["entries"]) if entry["status"] not in DONE]
    stop, started, loads = None, time.time(), 0
    for entry in todo:
        stop = None if entry["status"] == "unknown" else _wait_for_pace(state)
        if stop:
            break
        try:
            answer = _enter(state, entry, names or {})
        except (browser.BrowserError, store.BusyError) as error:
            answer = {"ok": False, "code": getattr(error, "code", "busy"), "error": str(error), "next": getattr(error, "next_step", None) or "the same form run goes on"}
        finally:
            state["alive_until"] = 0
            store.write_json(_path(name), state)
        loads += answer.get("page_loads", 0)
        if not answer["ok"]:
            stop = {**answer, "entry": entry["n"]}
            break
    state["alive_until"] = 0
    store.write_json(_path(name), state)
    return _result(state, section, stop, round(time.time() - started))


def _result(state: dict, section: dict, stop: dict | None, seconds: int) -> dict:
    rows = [{key: value for key, value in {"n": e["n"], "title": _title(e, section), "status": e["status"], "proof": e.get("proof")}.items() if value}
            for e in state["entries"]]
    left = [e["n"] for e in state["entries"] if e["status"] not in DONE]
    shown = _shown_order(state, section)
    base = {"entries": rows, "left": left, "order_shown": shown, "seconds": seconds}
    if stop:
        details = {key: value for key, value in stop.items() if key not in ("ok", "screenshot")}
        goes_on = f"the same form run {state['section']} --confirm {state['code']} goes on with {left}"
        return {"ok": False, **base, **details, "summary": f"{len(rows) - len(left)} of {len(rows)} are on the profile; stopped at {stop.get('entry', left[0])}: {stop['code']}",
                "next": f"{stop.get('next') or 'look at fields and buttons'}; {goes_on}"}
    is_in_order = shown == sorted(shown)
    if not is_in_order and len(shown) > 1 and shown == sorted(shown, reverse=True):  # (새 항목이 붙는 쪽을 이제 앎)
        _learn(state["section"], order="oldest_first" if section.get("order") == "newest_first" else "newest_first")
    return {**base, "is_in_order": is_in_order, "summary": f"all {len(rows)} entries are on the profile" + ("" if is_in_order else ", in another order"),
            "next": f"tell the user what was read back; form remove {state['section']} --entry TITLE takes one out" if is_in_order
                    else f"order_shown differs: after a yes take them out with form remove {state['section']} and run the list again; the right direction is learned now"}


def remove(name: str, title: str | None, confirm: str | None) -> dict:
    """form remove: the code first (nothing is opened), then the same command with --confirm deletes this one entry"""
    _section(name)
    if not title:
        raise store.SettingError("form remove needs --entry with the entry's exact title")
    code = hashlib.sha256(json.dumps([store.settings()["expected_account"], "remove", name, title], ensure_ascii=False).encode()).hexdigest()[:form_session.CODE_LENGTH]
    if confirm != code:
        return {"code": "confirm_mismatch" if confirm else "ok", "ok": not confirm, "confirm_code": code, "summary": f"would delete {title!r}; nothing is opened",
                "next": f"after a yes for exactly this entry: the same command with --confirm {code}"}
    refused = realtest.refusal_for({"action": f"form-remove-{name}", "values": {}}) or history.pacing_refusal(store.settings(), recipes.is_local_site())
    if refused:
        return refused
    pressed = []
    session = {"id": f"remove-{code}", "section": name}
    result = form_session.run_plan(form_session.engine_plan(session, "form-remove", title=title, before_press=lambda: pressed.append(True),
                                                            list_way=_ways().get(name, {}).get("list_way")))
    form_session.log(session, "remove", result)
    _learn(name, list_way=result.get("list_way"))
    if pressed and not recipes.is_local_site():
        history.record_submit()
    if not result.get("pressed"):
        return {**result, "ok": False}
    if not result["is_read_back"]:
        return {"ok": False, "code": "result_unknown", "error": "delete was pressed but the entry still shows", "next": f"form open {name} shows what is there now"}
    return {"summary": f"{title!r} is gone from the list", "page_loads": result.get("page_loads", 0), "next": "tell the user it is taken out"}

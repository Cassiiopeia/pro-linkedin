"""form open | fill | press | save | undo: enter any profile section through LinkedIn's own edit form.
The scripts do the mechanics; which field gets what is the agent's choice. Saved only with the code of what the user saw"""
from __future__ import annotations

import hashlib
import json
import secrets
import sys
import time
from pathlib import Path

from linkedin_ops.input_text import read_input
from linkedin_ops import confirm_code, browser, commands, history, paths, realtest, recipes, store

SECTIONS_PATH = Path(__file__).with_name("form_sections.json")
RADIOS_SHOWN = 8
SAVED_KEPT = 30  # 되돌리기용 기록 개수
SESSION_VALID_SECONDS = 86400
BANNER_SUFFIXES, BANNER_MAX_MEGABYTES = (".png", ".jpg", ".jpeg"), 8
PICTURE_TEXT = "the form as it is filled now; nothing is saved yet"
PICTURE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".heic")
SAVE_NEXT = "show preview to the user; after a yes for exactly that: form save --confirm {code}"


def sections() -> dict:
    return json.loads(SECTIONS_PATH.read_text(encoding="utf-8"))


def _folder() -> Path:
    folder = paths.work_dir("form")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _current() -> dict | None:
    return store.read_json(_folder() / "current.json", None)


def _keep(session: dict) -> None:
    store.write_json(_folder() / "current.json", session)


def _saved() -> list[dict]:
    return store.read_json(_folder() / "saved.json", [])


def ways() -> dict:
    """What worked on this account before: how a section opens, on which side a list grows"""
    return store.read_json(_folder() / "ways.json", {})


def learn(section: str, **found) -> None:
    known = ways()
    known[section] = {**known.get(section, {}), **{name: value for name, value in found.items() if value}}
    store.write_json(_folder() / "ways.json", known)


def engine_plan(session: dict, mode: str, **more) -> dict:
    shot = paths.shots_dir() / f"form-{session['id']}-{mode}.png"
    data = sections()
    return {"mode": mode, "section": {"read_back": "list", **data["sections"][session["section"]]}, "save_words": data["save_words"],
            "stamp": session["id"], "entry": session.get("entry"), "entry_id": session.get("entry_id"), "button": session.get("button"),
            "notices_allowed": list(session.get("notices_allowed", [])), "expected_account": store.settings()["expected_account"],
            "screenshot": str(shot), "mask_words": commands._mask_words(), "is_signin_allowed": mode == "form-open", **more}


def run_plan(plan: dict) -> dict:
    with store.single_action_lock():
        return browser.run_engine(plan)


def log(session: dict, stage: str, result: dict) -> None:
    """(값은 기록하지 않음)"""
    history.log_run({"action": f"form-{session['section']}", "stage": stage, "ok": result.get("ok"), "code": result.get("code"),
                     "outcome": result.get("outcome"), "opened_by": result.get("opened_by")})


def _for_agent(fields: list[dict]) -> list[dict]:
    """Only what decides the next step: text around a field when it has no label of its own, long rows of choices as one line"""
    radios = [field for field in fields if field["kind"] == "radio"]
    shown = [field for field in fields if field["kind"] != "radio" or len(radios) <= RADIOS_SHOWN]
    rows = [{name: value for name, value in field.items() if name != "key" and (name != "nearby" or not field["label"] or field["nearby"].startswith(field["label"]))}
            for field in shown]
    return rows if len(shown) == len(fields) else [*rows, {"kind": "radio", "count": len(radios), "label": f"{radios[0]['label']} ... {radios[-1]['label']}"}]


def _remember_fields(session: dict, result: dict) -> list[dict]:
    """Keeps what the form holds now; answers the fields the agent has not seen yet"""
    known = {field["key"] for field in session.get("fields", [])}
    session["fields"] = [{name: field[name] for name in ("id", "key", "label", "kind")} for field in result["fields"]]
    for field in result["fields"]:
        session["before"].setdefault(field["key"], field["value"])
    session["url_path"] = result["url_path"]
    return _for_agent([field for field in result["fields"] if field["key"] not in known])


def _picture(result: dict, text: str) -> dict:
    """The picture is taken only when a step needs a look"""
    return {"screenshot": result["screenshot"], "picture_text": text} if result.get("screenshot") else {}


def banner_problem(record: dict) -> str | None:
    if Path(record["name"]).suffix.lower() not in BANNER_SUFFIXES:
        return f"{record['name']}: a banner is a {', '.join(BANNER_SUFFIXES)} file"
    return f"{record['name']} is larger than {BANNER_MAX_MEGABYTES} MB" if record["kilobytes"] > BANNER_MAX_MEGABYTES * 1024 else None


def open_form(section: str, entry: str | None, file: str | None = None) -> dict:
    data = sections()["sections"]
    if section not in data:
        return {"ok": False, "code": "bad_args", "error": f"unknown section {section!r}", "next": f"form open {'|'.join(data)}"}
    refused = realtest.refusal_for({"action": f"form-{section}", "values": {}})
    if refused:
        return refused
    last = _current() or {}
    session = {"id": secrets.token_hex(4), "section": section, "entry": entry, "status": "open", "created": time.time(), "before": {},
               "notices_allowed": [], "files": [], "picked": []}
    record = file_record(file) if file else None
    problem = banner_problem(record) if record and section == "banner" else None
    if problem:
        return {"ok": False, "code": "bad_input", "error": problem, "next": "banner render --out FILE.png makes a fitting picture"}
    kept = _folder() / f"banner-{session['id']}"
    result = run_plan(engine_plan(session, "form-open", keep_banner=str(kept), file=record["path"] if record else None))
    log(session, "open", result)
    if not result.get("ok"):
        return result
    fields = _remember_fields(session, result)
    opened_by = result.get("opened_by") or ""
    session.update(entry_id=result.get("entry_id"), entries_before=result["entries"], banner_before=result.get("banner_before"),
                   kept_file=result.get("kept_file"), entry_path=opened_by if entry and opened_by.startswith("/") else None)
    _keep(session)
    if record and "picture_marks" in result:
        return _picture_ready(session, record, result)
    answer = {"section": section, "title": result["title"], "fields": fields, "buttons": result["buttons"], "entries": result["entries"],
              "switched_off": result["switched_off"],
              **_picture(result, "what the window shows now"),
              **({"file_problem": result.get("file_problem") or "the page does not show the picture"} if record else {}), "page_loads": result.get("page_loads", 0)}
    if last.get("status") == "unknown" and last.get("section") == section:
        answer["check_first"] = "the last save here was not proven: look in entries and fields whether it is there before entering it again"
    if not result["is_form_open"]:
        return {**answer, "code": "form_not_open_yet", "summary": "the page is open but no form came up by itself",
                "next": "form press \"NAME\" with the button that leads to the form (names in buttons)"}
    return {**answer, "summary": f"{data[section]['title']}: {len(fields)} fields; nothing is changed",
            "next": "form fill --values - with {field id or label: value}; a picture goes in with form press \"BUTTON\" --file PATH when there is no file field"}


def _has_picture(files: list[dict]) -> bool:
    return any(Path(file["name"]).suffix.lower() in PICTURE_SUFFIXES for file in files)


def _keep_marks(session: dict, result: dict) -> None:
    """What the pictures look like in the answer that is about to be shown"""
    session["picture_marks"] = result.get("picture_marks") or []
    session["had_preview"] = session.get("had_preview") or bool(session["picture_marks"])


def _picture_ready(session: dict, record: dict, result: dict) -> dict:
    """The picture is in the editor: the same answer as a fill, ready for the yes"""
    session.update(status="filled", shown={field["key"]: field["value"] for field in result["fields"]}, files=[record],
                   save_button=result["save_button"])
    _keep_marks(session, result)
    session["before"] = dict(session["shown"])
    session["code"] = _code(session)
    _keep(session)
    return {"section": session["section"], "preview": _preview(session, session["shown"]), "confirm_code": session["code"],
            "save_button": result["save_button"], "complaints": result["complaints"], "can_undo": bool(session["kept_file"]) or not session["banner_before"],
            "page_loads": result.get("page_loads", 0), "summary": "the picture is in LinkedIn's editor; nothing is saved",
            "next": f"yes already given for this picture: form save --confirm {session['code']}; else show the picture and ask"}


def _need_session() -> tuple[dict | None, dict | None]:
    session = _current()
    if not session or session["status"] not in ("open", "filled") or time.time() - session["created"] > SESSION_VALID_SECONDS:
        return None, {"ok": False, "code": "no_open_form", "error": "no form is open for filling", "next": "form open SECTION"}
    return session, None


def file_record(path: str) -> dict:
    file = Path(path).expanduser()
    if not file.is_file():
        raise store.SettingError(f"no such file: {file.name}")
    return {"path": str(file), "name": file.name, "kilobytes": file.stat().st_size // 1024, "hash": hashlib.sha256(file.read_bytes()).hexdigest()}


def _with_files(session: dict, values: dict) -> tuple[dict, list[dict]]:
    """Values for file fields become checked paths"""
    kinds = {name: field["kind"] for field in session["fields"] for name in (field["id"], field["key"], field["label"])}
    files = {name: file_record(str(value)) for name, value in values.items() if kinds.get(name) == "file"}
    return {name: files[name]["path"] if name in files else value for name, value in values.items()}, list(files.values())


def _preview(session: dict, shown: dict) -> list[dict]:
    """Every value that differs from the form as it opened, old > new"""
    rows = []
    for key, value in shown.items():
        group, label, kind, _ = key.rsplit(" | ", 3) if key.count(" | ") == 3 else ("", key, "", "")
        if kind != "file" and value != session["before"].get(key, ""):
            rows.append({"field": f"{group} > {label}" if group else label, "before": session["before"].get(key, ""), "after": value})
    rows += [{"field": row["field"], "chosen": row["text"]} for row in session["picked"]]
    return rows + [{"field": "file", "after": f"{file['name']} ({file['kilobytes']} KB)"} for file in session["files"]]


def _code(session: dict) -> str:
    """Changes with the account, entry, any value on the form, a file, how its picture looked or the button: one yes covers exactly this"""
    content = [store.settings()["expected_account"], session["section"], session.get("entry_id"), session["shown"], session["picked"],
               [file["hash"] for file in session["files"]], session.get("picture_marks"), session.get("save_button"), session["id"]]
    return confirm_code.code_of(content)


def read_json_input(source: str | None):
    return json.loads(read_input(source))


def _read_values(source: str | None) -> dict:
    values = read_json_input(source)
    if not isinstance(values, dict):
        raise store.SettingError('values are one JSON object: {"field id or label": "text", "f7": true, "f2": {"text": "Exa", "pick": 1}}')
    return values


def fill(values: dict, button: str | None = None) -> dict:
    session, refused = _need_session()
    if refused:
        return refused
    values, files = _with_files(session, values)
    if button:
        session["button"] = button
    result = run_plan(engine_plan(session, "form-fill", values=values, has_picture=_has_picture(session["files"] + files),
                                  had_preview=session.get("had_preview")))
    log(session, "fill", result)
    if not result.get("ok"):
        return result
    fresh = _remember_fields(session, result)
    again = {row["key"] for row in result["picked"]}
    session.update(status="filled", shown=result["shown"], notices_allowed=result["notices_allowed"], save_button=result["save_button"],
                   files=session["files"] + files, picked=[row for row in session["picked"] if row["key"] not in again] + result["picked"])
    _keep_marks(session, result)
    session["code"] = _code(session)
    _keep(session)
    preview = _preview(session, result["shown"])
    answer = {"preview": preview, "problems": result["problems"], "notes": result["notes"], "complaints": result["complaints"],
              "required_empty": result["required_empty"], "new_fields": fresh, "save_button": result["save_button"],
              "network_notice": "on" if result["notices_on"] or result["notices_allowed"] else "off",
              **_picture(result, PICTURE_TEXT), "page_loads": result.get("page_loads", 0)}
    if not preview:
        return {**answer, "summary": "nothing differs from the form as it opened", "next": "form fill --values - with a value to change"}
    if result["save_button"] is None:
        return {**answer, "buttons": result["buttons"], "summary": "filled; which button saves is not clear",
                "next": "form fill --values - --button NAME (from buttons), with {} as values"}
    is_clean = not (result["problems"] or result["required_empty"] or result["complaints"])
    next_step = SAVE_NEXT.format(code=session["code"])
    return {**answer, "confirm_code": session["code"], "summary": f"{len(preview)} values on the form; nothing is saved",
            "next": next_step if is_clean else "settle problems, required_empty and complaints with form fill first (an old field may be left as it is), then " + next_step}


def press(name: str | None, nth: int | None, file: str | None) -> dict:
    """Press a button that leads further, or (without a name) only look again"""
    session, refused = _need_session()
    if refused:
        return refused
    record = file_record(file) if file else None
    result = run_plan(engine_plan(session, "form-press", press=name, nth=nth, file=record["path"] if record else None,
                                  has_picture=_has_picture(session["files"] + ([record] if record else [])), had_preview=session.get("had_preview")))
    log(session, "press", result)
    if not result.get("ok"):
        return result
    session["files"] += [record] if record else []
    session["had_preview"] = session.get("had_preview") or bool(result.get("picture_marks"))
    _remember_fields(session, result)
    session["status"] = "open"  # (화면이 바뀌었으니 새 코드가 필요)
    _keep(session)
    return {"title": result["title"], "fields": _for_agent(result["fields"]), "buttons": result["buttons"], "save_button": result["save_button"],
            "complaints": result["complaints"], "is_form_open": result["is_form_open"], **_picture(result, PICTURE_TEXT),
            "summary": f"{len(result['fields'])} fields; nothing is saved",
            "next": "form fill --values - (use {} to get the code for what is shown now)"}


def remember_saved(session: dict, result: dict) -> None:
    """Old and new values stay on this computer, so that the change can be taken back"""
    changed = {key: value for key, value in session["shown"].items() if value != session["before"].get(key, "")}
    rows = _saved()
    for row in rows:
        row["is_undone"] = row.get("is_undone") or row["id"] == session.get("undo_of")
    rows.append({"id": session["id"], "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "section": session["section"],
                 "is_edit": bool(session.get("entry")) or session["section"] in ("headline", "about"),
                 "entry_id": result.get("entry_id") or session.get("entry_id"), "before": {key: session["before"].get(key, "") for key in changed},
                 "after": changed, "kept_file": session.get("kept_file"), "is_undone": bool(session.get("undo_of"))})
    store.write_json(_folder() / "saved.json", rows[-SAVED_KEPT:])


def save(confirm: str | None) -> dict:
    session = _current()
    if not session or session["status"] != "filled":
        return {"ok": False, "code": "not_ready", "error": f"the form is {session['status'] if session else 'not open'}",
                "next": "form open SECTION, then form fill" if not session or session["status"] != "open" else "form fill --values -"}
    if confirm != session["code"]:
        return {"ok": False, "code": "confirm_mismatch", "error": "the code does not match what the user saw", "pressed": False,
                "next": "form fill --values - with {} shows the form again and gives its code"}
    refused = realtest.refusal_for({"action": f"form-{session['section']}", "values": {}}) \
        or history.pacing_refusal(store.settings(), recipes.is_local_site())
    if refused:
        return refused
    changed = {key: value for key, value in session["shown"].items() if value != session["before"].get(key, "") and " | file | " not in key}
    plan = engine_plan(session, "form-save", shown=session["shown"], picked=session["picked"], changed=changed, button=session["save_button"],
                 entries_before=session["entries_before"], entry_path=session.get("entry_path"), banner_before=session.get("banner_before"),
                 has_picture=_has_picture(session["files"]), picture_marks=session.get("picture_marks"))
    session["status"] = "unknown"  # (누르기 전에 기록: 여기서 끊겨도 두 번 저장하지 않음)
    _keep(session)
    try:
        result = run_plan(plan)
    except browser.BrowserError as error:
        if error.code == "browser_not_open":
            session["status"] = "filled"
            _keep(session)
        raise
    log(session, "save", result)
    if not result.get("pressed"):
        session["status"] = "filled"
        _keep(session)
        return {**result, "ok": False}
    return _after_press(session, result)


def _after_press(session: dict, result: dict) -> dict:
    picture = {**_picture(result, "the window after the save button"), "page_loads": result.get("page_loads", 0)}
    if result["outcome"] in ("complained", "another_window"):
        session["status"] = "open"
        _remember_fields(session, result)
        _keep(session)
        is_refused = result["outcome"] == "complained"
        return {"ok": False, "code": "not_saved_yet" if is_refused else "another_window", "complaints": result["complaints"], **picture,
                "fields": _for_agent(result["fields"]), "buttons": result["buttons"], "title": result["title"],
                "error": "LinkedIn did not accept the form; nothing was saved" if is_refused else "LinkedIn opened one more window; the entry is not seen yet",
                "next": "change the fields named in complaints with form fill, show it again" if is_refused
                        else "finish this window with form press or form fill, show it, save it with its own yes"}
    if not recipes.is_local_site():
        history.record_submit()
    if not result.get("is_read_back"):
        return {"ok": False, "code": result.get("code") if result.get("code") == "protection_check" else "result_unknown", **picture,
                "reason": result.get("reason"), "error": "the save button was pressed but the new value was not found afterwards",
                "next": result.get("next") or f"do not save again; form open {session['section']} shows what is there now"}
    session["status"] = "saved"
    _keep(session)
    remember_saved(session, result)
    return {"summary": "saved and read back", "proof": result["proof"], "entry_id": result.get("entry_id"), **picture,
            "next": "tell the user what was checked (proof); form undo takes it back after a new yes"}


def undo() -> dict:
    """The last save, put back: fills the old values and shows them; the user's new yes saves them"""
    record = next((row for row in reversed(_saved()) if not row["is_undone"]), None)
    if not record:
        return {"ok": False, "code": "nothing_to_undo", "error": "no save to take back", "next": None}
    section = sections()["sections"][record["section"]]
    if record["section"] == "banner":
        if not record.get("kept_file"):
            return {"ok": False, "code": "nothing_to_undo", "error": "there was no banner before this one, so there is no old picture to put back",
                    "next": "offer another picture: form open banner --file PATH"}
        return _mark_undo(record, open_form("banner", None, record["kept_file"]))
    if not record["is_edit"]:
        action = section.get("delete_action")
        name = next((value for key, value in record["after"].items() if isinstance(value, str) and value), "")
        return {"code": "undo_by_delete", "entry_id": record["entry_id"], "added": record["after"],
                "summary": "this entry was new; taking it back means deleting it",
                "next": f"prepare {action} --input - with {json.dumps({'id': record['entry_id'], section['delete_name']: name}, ensure_ascii=False)}, "
                        "show it, one yes" if action and record["entry_id"] else "the user deletes it on LinkedIn: pencil on the entry > Delete"}
    opened = open_form(record["section"], record["entry_id"] if section.get("list") else None)
    if not opened.get("ok", True) or opened.get("code") == "form_not_open_yet":
        return opened
    return _mark_undo(record, fill(record["before"]))


def _mark_undo(record: dict, answer: dict) -> dict:
    """The save that follows counts as the undo of this record"""
    if answer.get("confirm_code"):
        _keep({**_current(), "undo_of": record["id"]})
    return answer


def command(args) -> dict:
    """form open SECTION | fill --values F | press NAME | look | save --confirm CODE | undo | remove"""
    if args.action == "remove":
        from linkedin_ops import form_remove
        return form_remove.remove(args.name or "", args.entry, args.confirm)
    if args.action == "open":
        return open_form(args.name or "", args.entry, args.file)
    if args.action == "fill":
        return fill(_read_values(args.values), args.button)
    if args.action in ("press", "look"):
        if args.action == "press" and not args.name:
            return {"ok": False, "code": "bad_args", "error": "form press needs a button name", "next": "form look"}
        return press(args.name if args.action == "press" else None, args.nth, args.file)
    return save(args.confirm) if args.action == "save" else undo()

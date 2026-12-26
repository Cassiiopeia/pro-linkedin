"""profile set: everything one yes covers goes onto the profile with one command, in one window.
--plan FILE shows the list and its code; --confirm CODE enters it; --resume goes on with what is left. Nothing is entered twice"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from linkedin_ops import browser, form_session, history, paths, realtest, recipes, set_plan, start, store, text_entry
from linkedin_ops.profile_apply_approved import TEXT_SECTIONS

VALUE_NAMES = {"link": "url", "picture": "image", "issuing_organization": "organization"}  # 다른 명령의 이름 > 계획의 이름
DONE = ("saved", "already_there")
WAIT_STEP_SECONDS = 5
# 양식 도구가 아니라 글 한 칸을 바꾸는 섹션 (값 이름 = 섹션 이름)
TEXTS = {name: {"title": name.capitalize(), "main_role": name, "roles": {name: ""}} for name in TEXT_SECTIONS}


def _state_path() -> Path:
    return paths.work_dir("form", "set-state.json")


def _sections() -> dict:
    """Sections this command enters"""
    forms = {name: recipe for name, recipe in form_session.sections()["sections"].items() if "roles" in recipe or name == "banner"}
    return {**TEXTS, **forms}


def _text_problem(section: str, values: dict, before) -> str | None:
    """Headline or About: the same length and field rules as `prepare`, before anything is shown"""
    try:
        text_entry.plan(TEXT_SECTIONS[section][0], values.get(section, ""), (before or {}).get(section))
    except ValueError as error:
        return str(error)
    return None


def _rows(raw) -> list[dict]:
    """Entries of a plan file: {"entries": [{section, values}]}, or the shape of `featured preview` ({"banner", "cards"})"""
    if isinstance(raw, list):
        return raw
    rows = [{"section": "banner", "values": {"image": raw["banner"]["image"]}}] if raw.get("banner") else []
    rows += [{"section": name, "values": {name: raw[name]}} for name in TEXT_SECTIONS if raw.get(name)]
    rows += [{"section": "featured", "values": {name: value for name, value in card.items() if name in ("title", "description", "link", "url", "image", "picture")}}
             for card in raw.get("cards", [])]
    return rows + raw.get("entries", [])


def _plain_values(given: dict, roles: dict) -> dict:
    """Names and shapes of the other commands > the fields of LinkedIn's form: "2024-03" > year and month, bullets > text"""
    values = {VALUE_NAMES.get(name, name): value for name, value in given.items() if value not in (None, "", [])}
    for kind in ("start", "end"):
        if f"{kind}_date" in values:
            year, _, month = str(values.pop(f"{kind}_date")).partition("-")
            values[f"{kind}_year"] = year
            if month:
                values[f"{kind}_month"] = month.split("-")[0]
    if "bullets" in values:
        values["description"] = "\n".join(values.pop("bullets"))
    if "is_current" in roles and values.get("start_year"):  # (폼은 이 칸에 따라 종료일을 보이거나 숨김)
        values.setdefault("is_current", not values.get("end_year"))
    return {name: value if isinstance(value, bool) else str(value) for name, value in values.items()}


def _checked(rows: list[dict]) -> tuple[list[dict], list[str]]:
    """(entries ready for the plan, what is wrong with them)"""
    entries, problems, seen = [], [], set()
    for n, row in enumerate(rows, 1):
        recipe = _sections().get(row.get("section"))
        if recipe is None:
            problems.append(f"{n}: section {row.get('section')!r} is not entered here; known: {', '.join(_sections())}")
            continue
        if row["section"] in TEXTS:
            name, values = row["section"], row.get("values", {})
            problem = _text_problem(name, values, row.get("before"))
            problems += [f"{n}: {problem}"] if problem else []
            problems += [f"{n}: {name} is in the set twice"] if (name,) in seen else []
            seen.add((name,))
            entries.append({**{key: row[key] for key in ("action", "before") if key in row}, "section": name, "values": values})
            continue
        roles, main_role = recipe.get("roles", {}), recipe.get("main_role", "image")
        values = _plain_values(row["values"], roles)
        unknown = [name for name in values if name not in roles and name != "image"]
        is_change = bool(row.get("change"))
        if is_change:  # (있는 항목 고치기: 바꿀 값만. 링크는 LinkedIn 이 바꾸게 하지 않음)
            values.pop("is_current", None)
            values.update({name: "" for name in row.get("clear", [])})  # (되돌리기: 전에 비어 있던 칸은 비움)
            problems += [f"{n}: changing {row['change']!r} needs a list section and at least one new value"] if not recipe.get("list") or not values else []
            problems += [f"{n}: the link of a card cannot be changed; take the card out and enter it again"] if row["section"] == "featured" and "url" in values else []
        missing = [name for name in [main_role, *recipe.get("needed", [])] if not values.get(name)] if not is_change else []
        problems += [f"{n}: unknown {', '.join(unknown)}; known: {', '.join(roles)}, image"] if unknown else []
        problems += [f"{n}: {', '.join(dict.fromkeys(missing))} is missing"] if missing else []
        if values.get("image"):
            record = form_session.file_record(values["image"])
            values["image"] = str(Path(record["path"]).resolve())
            problem = form_session.banner_problem(record) if row["section"] == "banner" else None
            problems += [f"{n}: {problem}"] if problem else []
        key = (row["section"], "change", row["change"]) if is_change else (row["section"], *[str(values.get(role)) for role in recipe.get("same_as", [main_role])])
        problems += [f"{n}: {row.get('change') or values.get(main_role)!r} is in the set twice"] if key in seen else []
        seen.add(key)
        entries.append({**{name: row[name] for name in ("action", "before", "change", "clear") if name in row}, "section": row["section"], "values": values})
    return entries, problems


def plan(source: str | None) -> dict:
    return plan_rows(_rows(form_session.read_json_input(source)))


def plan_rows(rows: list[dict]) -> dict:
    """The set as it will be entered, and its code. Nothing is opened"""
    entries, problems = _checked(rows)
    if problems or not entries:
        return {"ok": False, "code": "bad_plan", "problems": problems or ["the set is empty"], "error": "the set cannot be entered as it is",
                "next": "fix it and run profile set --plan again; nothing was opened"}
    data = set_plan.write(store.settings()["expected_account"], entries)
    return {"entries": [{"n": n, "section": e["section"], **({"change": e["change"]} if e.get("change") else {}), **e["values"],
                         **({"before": e["before"]} if e.get("before") else {})} for n, e in enumerate(entries, 1)], "confirm_code": data["code"],
            "summary": f"{len(entries)} items, nothing is entered",
            "next": f"show every item in full, one yes for the whole set; then profile set --confirm {data['code']} (in the background)"}


def _load(confirm: str | None, is_resume: bool) -> tuple[dict | None, dict | None]:
    """(state of the newest plan, None) or (None, refusal). A state belongs to one preview: the same content shown again
    has the same code, so the time it was shown tells the two apart"""
    data, why = set_plan.load()
    state = store.read_json(_state_path(), None)
    if data is None:
        return None, {"ok": False, "code": "not_approved", "error": why, "next": "show the set again and ask"}
    wanted = state["code"] if is_resume and state and not confirm else confirm
    if data["code"] != wanted:
        return None, {"ok": False, "code": "confirm_mismatch", "error": "this is not the code of the newest set; an older set is not entered",
                      "next": "show the newest set (profile set --plan FILE or featured preview) and ask"}
    if data["account"] != store.settings()["expected_account"]:
        return None, {"ok": False, "code": "confirm_mismatch", "error": "the set was shown for another account", "next": "show the set again and ask"}
    if state and state["code"] == data["code"] and state.get("made_at") == data.get("made_at"):
        return state, None
    if not confirm:
        return None, {"ok": False, "code": "confirm_mismatch", "error": "this set has no yes yet; --resume goes on with an approved set only",
                      "next": "show the set and ask; then profile set --confirm CODE"}
    entries, problems = _checked(data["entries"])
    if problems:
        return None, {"ok": False, "code": "bad_plan", "problems": problems, "error": "the set cannot be entered as it is", "next": "fix it, show it again"}
    # 이전 승인에서는 "결과를 모름" 만 넘겨받음: 먼저 보고, 다시 누르지 않음. 끝난 것은 프로필에서 다시 확인
    unproven = [_content(e) for e in (state or {}).get("entries", []) if e["status"] == "unknown"]
    return {"code": data["code"], "made_at": data.get("made_at"), "entries": [
        {"n": n, **e, "picture_hash": row.get("picture_hash"), "status": "unknown" if _content(e) in unproven else "pending"}
        for n, (e, row) in enumerate(zip(entries, data["entries"]), 1)]}, None


def _content(entry: dict) -> tuple:
    return entry["section"], entry.get("change"), entry["values"]


def _is_counted(state: dict) -> bool:
    """The set counts as one action for the 24 hours it stays in the ledger"""
    return time.time() - state.get("counted_at", 0) < history.DAY_SECONDS


def _name(entry: dict, recipe: dict) -> str:
    if entry["section"] in TEXTS or entry["section"] == "banner":
        return recipe.get("title", "Banner")
    title = " ".join(str(entry["values"].get(recipe["main_role"], entry.get("change"))).split())
    return f"{recipe['title']}: " + (f"{entry['change']} > {title}" if entry.get("change") not in (None, title) else title)


def _show(text: str) -> None:
    """Progress for the one who watches; the answer itself is the JSON at the end"""
    print(text, file=sys.stderr, flush=True)


def _wait_for_pace() -> dict | None:
    """The whole set counts as one action: one gap before it, none inside"""
    while True:
        refusal = history.pacing_refusal(store.settings(), recipes.is_local_site())
        if not refusal or refusal["code"] != "too_soon":
            return refusal
        _show(f"starts in {refusal['wait_seconds']} s")
        time.sleep(min(refusal["wait_seconds"] + 1, WAIT_STEP_SECONDS))


def _known_banner(entry: dict) -> str | None:
    """Key of the banner that this same picture got when it was saved earlier"""
    known = form_session.ways().get("banner", {})
    return known.get("key") if entry["section"] == "banner" and known.get("picture_hash") == entry["picture_hash"] else None


def _teller(state: dict, recipes_of: dict):
    """Stores each step before the next one starts, so that a stop anywhere loses nothing"""
    by_number, total = {entry["n"]: entry for entry in state["entries"]}, len(state["entries"])

    def tell(number: int, **facts) -> None:
        entry = by_number[number]
        for name in ("code", "error", "labels", "boxes", "shown_value", "buttons", "missing", "complaints", "screenshot"):
            entry.pop(name, None)
        entry.update(facts)
        if facts["status"] == "unknown" and not _is_counted(state):  # (첫 저장 직전: 세트 전체가 한 번으로 셈)
            state["counted_at"] = time.time()
            if not recipes.is_local_site():
                history.record_submit()
        store.write_json(_state_path(), state)
        store.keep_action_lock()
        if entry.get("banner_key"):
            form_session.learn("banner", key=entry["banner_key"], picture_hash=entry["picture_hash"])
        if "seconds" in facts:
            _show(f"{number}/{total} {_name(entry, recipes_of[entry['section']])}: {facts['status'].replace('_', ' ')}"
                  + (f" ({facts['code']})" if facts.get("code") else "") + f", {facts['seconds']} s")

    return tell


def run(confirm: str | None, is_resume: bool, names: dict, retry: int | None) -> dict:
    state, refused = _load(confirm, is_resume)
    refused = refused or realtest.refusal_for({"action": "profile-set", "values": {}})
    if refused:
        return refused
    recipes_of = _sections()
    for entry in state["entries"]:
        if entry["n"] == retry and entry["status"] == "unknown":
            entry["status"] = "pending"
    todo = [{**entry, "names": names.get(entry["section"]), "known_banner_key": _known_banner(entry)} for entry in state["entries"] if entry["status"] not in DONE]
    for entry in todo:
        if entry["section"] in TEXTS:
            entry["text_plan"] = text_entry.plan(TEXT_SECTIONS[entry["section"]][0], entry["values"][entry["section"]],
                                                 entry.get("before", {}).get(entry["section"]))
    if not todo:
        return _already_run(state, recipes_of)
    refused = None if _is_counted(state) else _wait_for_pace()
    if refused:
        return refused
    started, tell = time.time(), _teller(state, recipes_of)
    store.write_json(_state_path(), state)
    # (글 섹션은 양식 정의가 없음: 창을 여는 계획은 양식이 있는 섹션으로)
    session = {"id": f"set-{state['code']}", "section": next((e["section"] for e in todo if e["section"] not in TEXTS), "banner")}
    kept = paths.work_dir("form", f"banner-{state['code']}")
    by_number = {entry["n"]: entry for entry in state["entries"]}
    result = form_session.run_plan(form_session.engine_plan(
        session, "form-set", items=todo, sections=recipes_of, ways=form_session.ways(), keep_banner=str(kept), tell=tell,
        status_of=lambda number: by_number[number]["status"], is_signin_allowed=True))
    form_session.log(session, "set", result)
    for entry in state["entries"]:
        if entry["section"] == "banner" and entry["status"] == "saved" and not entry.get("can_undo"):
            entry["can_undo"] = bool(entry.get("kept_file"))
            form_session.remember_saved({"id": session["id"], "section": "banner", "shown": {}, "before": {}, "kept_file": entry.get("kept_file")}, {})
            store.write_json(_state_path(), state)
    if "sections" not in result:
        return {**result, "ok": False}
    for name, facts in result["sections"].items():
        form_session.learn(name, list_way=facts.get("list_way"))
    saved_now = {row["n"] for row in todo}
    start.update_entries([e for e in state["entries"] if e["n"] in saved_now and e["status"] in DONE])
    return _answer(state, recipes_of, result, round(time.time() - started, 1))


def _order(state: dict, recipes_of: dict, result: dict) -> dict:
    """Do the entries stand as approved; a list that grows on the other side than expected is remembered for the next set"""
    wrong = []
    for name, facts in result.get("sections", {}).items():
        recipe, titles = recipes_of[name], facts.get("titles") or []
        wanted = [" ".join(str(e["values"][recipe["main_role"]]).split()) for e in state["entries"] if e["section"] == name and not e.get("change")] if recipe.get("order") else []
        shown = [title for title in titles if title in wanted]
        expected = [title for title in wanted if title in shown]
        if list(dict.fromkeys(shown)) != expected:
            wrong.append({"section": name, "shown": shown})
            if len(expected) > 1 and shown == expected[::-1]:
                form_session.learn(name, order="oldest_first" if recipe["order"] == "newest_first" else "newest_first")
    return {"is_in_order": not wrong, **({"order_shown": wrong} if wrong else {})}


def _already_run(state: dict, recipes_of: dict) -> dict:
    """Nothing is left of this approval. The profile may have changed since, so this run claims nothing about it"""
    return {"ok": False, "code": "already_run", "error": "this approval was already carried out; nothing was entered or looked at now",
            "done_earlier": [{"n": e["n"], "item": _name(e, recipes_of[e["section"]])} for e in state["entries"]],
            "next": "to check the profile or enter them again: profile set --plan FILE, show it, one yes; what is there is not entered twice"}


def _fields_read(entry: dict, recipe: dict) -> tuple[list[str], list[str]]:
    """(values of this item that are read back from the site, values that are not looked at again)"""
    given = [name for name in entry["values"] if name != "is_current"]
    if entry["section"] == "banner":
        return ["another picture is shown"], []
    wanted = [recipe["main_role"], "description"] if entry.get("change") else recipe.get("same_as") or [recipe["main_role"]]
    return [name for name in given if name in wanted], [name for name in given if name not in wanted]


def _answer(state: dict, recipes_of: dict, result: dict, seconds: float) -> dict:
    """What is on the profile, what is not and why; details only for what needs a repair"""
    done = []
    for e in (e for e in state["entries"] if e["status"] in DONE):
        read, not_read = _fields_read(e, recipes_of[e["section"]])
        done.append({"n": e["n"], "item": _name(e, recipes_of[e["section"]]), "status": e["status"], "seconds": e.get("seconds", 0),
                     "read_back": read, **({"not_read_back": not_read} if not_read else {})})
    partly = "; only the fields in read_back were read from the profile" if any(row.get("not_read_back") for row in done) else ""
    left = [{"n": e["n"], "item": _name(e, recipes_of[e["section"]]), **{name: e[name] for name in
             ("status", "code", "error", "missing", "complaints", "labels", "boxes", "shown_value", "buttons", "tries") if e.get(name)}} for e in state["entries"] if e["status"] not in DONE]
    pictures = [e["screenshot"] for e in state["entries"] if e["status"] not in DONE and e.get("screenshot")]
    base = {"done": done, "not_done": left, "seconds": seconds, "page_loads": result.get("page_loads", 0), **_order(state, recipes_of, result)}
    if not left:
        return {**base, "summary": f"all {len(done)} items are on the profile{partly}",
                "next": "tell the user what was read back" + (" and that the fields in not_read_back were not looked at again" if partly else "")
                + ("" if base["is_in_order"] else "; the order differs: after a yes take them out with form remove and run a new set, the right side is remembered now")}
    unknown = [row["n"] for row in left if row["status"] == "unknown"]
    steps = [result["next"]] if result.get("next") else []
    steps += [f"look whether {unknown} are on the profile; only an item that is not there: add --retry N"] if unknown else []
    steps += ["a field was not recognised: add --names '{\"SECTION\": {\"role in missing\": \"label from labels\"}}'"] if any(row.get("missing") for row in left) else []
    for row in left:
        name = row["item"].lower()
        if boxes := row.get("boxes"):
            alike = len({box["text"] for box in boxes}) < len(boxes)
            steps.append(f"the box of the {row['item']} was not recognised: see boxes (label, kind, text)"
                         + ("; some hold the same text, only the label tells them apart: look at screenshot first" if alike else "")
                         + f", then add --names '{{\"{name}\": {{\"{name}\": \"its label\"}}}}'")
        if name == "banner" and row.get("code") == "no_file_field":
            steps.append("the banner editor was not recognised: enter it through the form route: form open banner, form press with names in buttons "
                         "(add --file PATH on the one that takes a picture), form fill --values - --button NAME with {}, "
                         "show the screenshot, one yes, form save --confirm CODE")
        if row.get("code") == "old_text_needed":
            steps.append(f"put shown_value into the plan as `before` of the {name} and show the set again (profile set --plan FILE), one yes")
    return {"ok": False, "code": result.get("code") or ("not_all_done" if done else left[0].get("code") or "not_done"), **base,
            **({"error": result["error"]} if result.get("error") else {}), **({"screenshot": pictures[0], "picture_text": "the form of the item that did not go in"} if pictures else {}),
            "summary": f"{len(done)} of {len(state['entries'])} items are on the profile", "next": "; ".join([*steps, "profile set --resume enters only what is left"])}


def undo() -> dict:
    """The changes of the last set the other way round, as a new plan with its own code"""
    state, rows = store.read_json(_state_path(), {}), []
    for entry in state.get("entries", []):
        was = entry.get("was") or {}
        if entry["section"] in TEXTS:
            # (전에 비어 있던 headline 은 되돌릴 수 없음: LinkedIn 이 빈 헤드라인을 받지 않음)
            old = was.get(entry["section"])
            if entry["status"] == "saved" and old is not None and not _text_problem(entry["section"], {entry["section"]: old}, None):
                rows.append({"section": entry["section"], "values": {entry["section"]: old}, "before": entry["values"]})
            continue
        values = {name: value for name, value in was.items() if value not in (None, "")}  # (False 는 값)
        empty = [name for name, value in was.items() if value == ""]
        if entry["status"] == "saved" and was:
            title = entry["values"].get(_sections()[entry["section"]]["main_role"], entry["change"])
            rows.append({"section": entry["section"], "change": " ".join(str(title).split()), "values": values, **({"clear": empty} if empty else {})})
    if not rows:
        return {"ok": False, "code": "nothing_to_undo", "error": "the last set changed no entry; a new entry comes out with form remove, the banner with form undo", "next": None}
    return plan_rows(rows)


def command(args) -> dict:
    """profile set --plan FILE | --confirm CODE | --resume [--names JSON] [--retry N] | --undo"""
    if args.undo:
        return undo()
    if args.plan:
        return plan(args.plan)
    if not args.confirm and not args.resume:
        return {"ok": False, "code": "bad_args", "error": "profile set needs --plan FILE, --confirm CODE or --resume", "next": "profile set --plan FILE"}
    return run(args.confirm, args.resume, json.loads(args.names) if args.names else {}, args.retry)

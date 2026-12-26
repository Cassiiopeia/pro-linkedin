"""Fill, press, save and read back a form that is already open. browser.py appends this file to page_engine.py"""

FILE_CHOOSER_WAIT_SECONDS = 4  # 파일 창이 뜨는 상한
FORM_CHANGE_WAIT_SECONDS = 10  # 파일을 넣은 뒤 양식 변화 상한
FORM_REOPEN_WAIT_SECONDS = 4  # 파일을 넣은 뒤 양식이 다시 열리는 상한
FORM_READBACK_ATTEMPTS = 2  # 저장 결과 다시 읽기 횟수
FORM_READBACK_RETRY_MILLISECONDS = 2000  # 다시 읽기 전 대기
BANNER_READBACK_WAIT_SECONDS = 5  # 배너 바뀜 확인 상한
FORM_FILL_ORDER = {"checkbox": 0, "switch": 0, "radio": 0, "file": 2}  # (스위치 먼저: 켜고 끄면 다른 칸이 생기거나 사라짐)
FORM_SAVING_WAIT_SECONDS = 120


def form_shown(fields: list[dict]) -> dict:
    """key > value of every field: what the yes covers"""
    return {field["key"]: field["value"] for field in fields}


def form_plain(value):
    return normalize(value) if isinstance(value, str) else value


def form_differences(expected: dict, fields: list[dict]) -> list[str]:
    """Fields that no longer hold the value the user saw, and filled fields that appeared since"""
    now = form_shown(fields)
    changed = [key for key, value in expected.items() if form_plain(now.get(key, "")) != form_plain(value)]
    return changed + [key for key, value in now.items() if key not in expected and value not in ("", False)]


def form_fill(page, plan: dict) -> dict:
    """Put the agent's values in, read everything back, take a picture. Nothing is saved"""
    page.on("filechooser", lambda chooser: None)
    form_require_stamp(page, plan)
    problems, notes, expected, picked = [], [], {}, []
    first = form_fields(page)
    order = {name: FORM_FILL_ORDER.get(found[0]["kind"], 1) if (found := form_field_named(first, name)) else 3 for name in plan["values"]}
    for name, wanted in sorted(plan["values"].items(), key=lambda pair: order[pair[0]]):
        fields = form_fields(page)  # (값마다 다시 읽음: 앞의 값이 칸을 만들거나 없앰)
        found = form_field_named(fields, name)
        if len(found) != 1:
            problems.append({"field": name, "problem": "several_fields" if found else "no_such_field",
                             "choose_from": [{"id": f["id"], "group": f.get("group"), "label": f["label"]} for f in found or fields]})
            continue
        field = found[0]
        answer = form_set(page, field, wanted)
        if field.get("is_network_notice") and wanted is True:
            plan["notices_allowed"].append(field["key"])
        where = {"id": field["id"], "field": field["label"], **({"group": field["group"]} if field.get("group") else {})}
        if answer.get("problem"):
            problems.append({**where, **answer})
        elif answer:
            notes.append({**where, **answer})
        if answer.get("picked"):
            picked.append({"key": field["key"], "field": field["label"], "text": answer["picked"]})
        elif not answer.get("problem") and field["kind"] not in ("file", "select", "menu"):
            expected[field["key"]] = wanted["text"] if isinstance(wanted, dict) else wanted
    page.wait_for_timeout(FORM_LOOK_MILLISECONDS)
    turned_off, still_on = form_quiet_notices(page, plan["notices_allowed"])
    state = form_state(page, plan)
    values = form_shown(state["fields"])
    for key, wanted in expected.items():  # (모든 값을 넣은 뒤: 뒤의 값이 앞의 칸을 바꿨는지)
        if form_plain(values.get(key, "")) != form_plain(wanted if isinstance(wanted, bool) else str(wanted)):
            problems.append({"field": key, "problem": "shows_something_else", "asked": wanted, "shown": values.get(key)})
    empty = [f["label"] for f in state["fields"] if f.get("required") and f["value"] in ("", False) and f["kind"] not in ("file", "radio")]
    return {"ok": True, **state, "shown": values, "picked": picked, "problems": problems, "notes": notes,
            "required_empty": empty, "switched_off": turned_off, "notices_on": still_on, "notices_allowed": plan["notices_allowed"],
            **({"picture_marks": form_picture_marks(page, plan.get("had_preview"))} if plan.get("has_picture") else {}),
            **({"screenshot": screenshot(page, plan)} if problems or state["complaints"] or plan.get("has_picture") else {})}


def form_press(page, plan: dict) -> dict:
    """Press one button that only leads further (add a link, upload a photo, next). Saving goes through `form save`"""
    form_require_stamp(page, plan)
    if plan.get("press"):
        name = plan["press"]
        rows = [row for row in form_button_rows(page) if names_pattern(name).match(row["name"])]
        if not rows or (len(rows) > 1 and not plan.get("nth")):
            raise StepFailed("button_not_unique" if rows else "button_not_found", f"{len(rows)} buttons are named {name!r}",
                             buttons=form_buttons(page), next="name one of buttons; for equal names add --nth 1, 2 ...")
        row = rows[min(plan.get("nth") or 1, len(rows)) - 1]
        steps = plan["section"].get("steps_before_save", [])
        is_form_shown = form_window(page) is not None or form_menu(page) is not None or form_is_open(page)
        section = plan["section"]
        leading_words = [*section.get("opener", []), *section.get("opener_on_list", []), *section.get("further", []),
                         *([section["list_opener"]] if section.get("list_opener") else [])]
        if not is_form_shown and row["name"] not in steps and not any(re.search(w, row["name"], re.IGNORECASE) for w in leading_words):
            raise StepFailed("not_pressed", f"no form is open, so only the section's own opening buttons are pressed, not {row['name']!r}",
                             next="run `form open` for the section again, or ask the user to do it in the window")
        if FORM_FORBIDDEN_WORDS.search(row["name"]):
            raise StepFailed("not_pressed", f"{row['name']!r} deletes something or reaches other people; the form tool does not press it")
        if (FORM_SENDING_WORDS.match(row["name"]) or row["isSubmit"]) and row["name"] not in steps:
            raise StepFailed("needs_yes", f"{row['name']!r} may save; it is pressed only after the user's yes",
                             next=f"form fill --values FILE --button \"{row['name']}\", show it, then form save --confirm CODE")
        choosers = []
        page.on("filechooser", choosers.append)
        before = form_look_of_window(page)
        form_press_control(row["element"])
        form_until(page, lambda: choosers or form_look_of_window(page) != before, FILE_CHOOSER_WAIT_SECONDS)
        if plan.get("file") and not choosers:
            page.wait_for_timeout(FORM_LOOK_MILLISECONDS * 2)
        before = form_look_of_window(page)
        if plan.get("file"):
            if choosers:
                choosers[0].set_files(plan["file"])
            elif page.locator("input[type=file]").count():
                page.locator("input[type=file]").last.set_input_files(plan["file"])
            else:
                raise StepFailed("no_file_field", "that button opened no file picker", **form_state(page, plan))
            form_until(page, lambda: form_look_of_window(page) != before, FORM_CHANGE_WAIT_SECONDS)
        form_wait_open(page, FORM_REOPEN_WAIT_SECONDS)
    is_open = form_is_open(page)
    if is_open:
        form_quiet_notices(page, plan["notices_allowed"])
    return {"ok": True, "is_form_open": is_open, **form_state(page, plan),
            **({"picture_marks": form_picture_marks(page, plan.get("had_preview"))} if plan.get("has_picture") else {}),
            **({} if plan.get("press") else {"screenshot": screenshot(page, plan)})}


def form_mark_window(page) -> list[str]:
    window = form_window(page)
    if window is not None:
        window.evaluate("(e, a) => e.setAttribute(a, '1')", FORM_WINDOW_ATTRIBUTE)
    return [field["id"] for field in form_fields(page)]


def form_still_shown(page, ids: list[str]) -> bool:
    """By its fields: LinkedIn may put its next question into the same window"""
    if not ids:
        return bool(visible(page.locator(f"[{FORM_WINDOW_ATTRIBUTE}]")))
    return any(visible(page.locator(f"[{FORM_FIELD_ATTRIBUTE}='{field_id}']")) for field_id in ids)


def form_is_saving(page) -> bool:
    """LinkedIn's own note that it is still working (the first link card took about a minute)"""
    return bool(visible(page.get_by_text(FORM_SAVING_WORDS)))


def form_wait_saving(page) -> None:
    deadline = time.time() + FORM_SAVING_WAIT_SECONDS
    while form_is_saving(page) and time.time() < deadline:
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS)


def form_wait_closed(page, ids: list[str], complaints_before: list[str]) -> tuple[str, list[str]]:
    """closed | complained (the page refused, nothing saved) | still_open"""
    started = time.time()
    while time.time() - started < (FORM_SAVING_WAIT_SECONDS if form_is_saving(page) else FORM_SAVE_WAIT_SECONDS):
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS * 2)
        check_login(page)
        if not form_still_shown(page, ids):
            return "closed", []
        new = [text for text in form_complaints(page) if text not in complaints_before]
        if new and time.time() - started > 2:
            return "complained", new
    return "still_open", []


def form_saved_values(page, plan: dict, address: str) -> bool:
    """Open the form in this spare tab and compare the values that were changed"""
    page.goto(address, wait_until="domcontentloaded")
    check_login(page)
    if not form_wait_open(page):
        return False
    now = form_shown(form_fields(page))
    return bool(plan["changed"]) and all(form_plain(now.get(key, "")) == form_plain(value) for key, value in plan["changed"].items())


def form_read_back(page, plan: dict) -> dict:
    """Proof in a separate tab: new row in the list, the same form holding the values, or another banner picture"""
    section, other = plan["section"], page.context.new_page()
    try:
        for attempt in range(FORM_READBACK_ATTEMPTS):
            if attempt:
                other.wait_for_timeout(FORM_READBACK_RETRY_MILLISECONDS)
            if section["read_back"] == "banner":
                other.goto(plan["base"] + OWN_PROFILE_PATH, wait_until="domcontentloaded")
                form_until(other, lambda: form_picture_key(other.evaluate(FORM_BANNER_SCRIPT)) not in ("", form_picture_key(plan.get("banner_before"))), BANNER_READBACK_WAIT_SECONDS)
                source = other.evaluate(FORM_BANNER_SCRIPT)
                if source and form_picture_key(source) != form_picture_key(plan.get("banner_before")):
                    return {"is_read_back": True, "proof": "the profile shows another banner picture", "banner_key": form_picture_key(source)}
                continue
            if section["read_back"] == "form" or plan.get("entry_path"):
                if form_saved_values(other, plan, plan["base"] + (plan.get("entry_path") or section["forms"][0])):
                    return {"is_read_back": True, "proof": "the form was opened again and holds the saved values", "entry_id": plan.get("entry_id")}
                continue
            rows = form_reach_list(other, plan)
            line = plan.get("proof_line")
            if line and form_count_title(other, line) > form_count_before(plan, line):
                row = next((row for row in rows if line in normalize(row["text"])), {})
                return {"is_read_back": True, "proof": f"the list now shows: {line}", "entry_id": row.get("id") if row.get("href") else None,
                        "lines": form_titles(other) if line in form_titles(other) else form_page_lines(other)}
            known = [row["text"] for row in plan["entries_before"]]
            for row in [] if line else rows:
                if row["text"][:FORM_ROW_CHARS] in known:
                    known.remove(row["text"][:FORM_ROW_CHARS])
                else:
                    return {"is_read_back": True, "proof": f"new in the list: {row['text']}",
                            "entry_id": row["id"] if row["href"] else None}
        return {"is_read_back": False}
    finally:
        other.close()


def form_save(page, plan: dict) -> dict:
    """One press of the save button, only while the form shows exactly what the user said yes to"""
    page.on("filechooser", lambda chooser: None)
    form_require_stamp(page, plan)
    changed = form_differences(plan["shown"], form_fields(page))
    words = "" if not plan["picked"] else form_plain(scope_of(page).locator("body").inner_text() if form_window(page) is None else form_window(page).inner_text())
    inputs = " ".join(str(value) for value in form_shown(form_fields(page)).values())
    changed += [row["field"] for row in plan["picked"] if row["text"].split(" | ")[0].strip() not in words + inputs]
    show_again = "run form fill --values - with {}, look at the new screenshot, show it to the person and ask again"
    if plan.get("has_picture") and not plan.get("picture_marks"):
        raise StepFailed("picture_not_compared", "the picture could not be compared with the one that was shown; nothing was pressed",
                         next=f"{show_again}; if this comes back, the person saves it in the window themselves")
    is_picture_same = not plan.get("has_picture") or plan["picture_marks"] == form_picture_marks(page, True)
    if changed or not is_picture_same:
        said = "the form no longer shows what the user said yes to" if changed else \
            "the address or placement of the picture is not what it was when shown; it may still be the same picture"
        raise StepFailed("values_differ", f"{said}; nothing was pressed", fields=changed + ([] if is_picture_same else ["picture"]),
                         next="form fill --values - with {} shows it again and gives a new code" if is_picture_same else show_again)
    _, still_on = form_quiet_notices(page, plan["notices_allowed"])
    if still_on:
        raise StepFailed("switch_not_off", "the switch that tells the network could not be turned off; nothing was pressed", fields=still_on)
    row = form_save_button(page, plan)
    if row is None:
        raise StepFailed("button_not_found", "no save button was found; nothing was pressed", buttons=form_buttons(page),
                         next="form fill --values - --button NAME with one of buttons, show it again")
    if FORM_FORBIDDEN_WORDS.search(row["name"]):
        raise StepFailed("not_pressed", f"{row['name']!r} is not a save button")
    if not row["element"].is_enabled():
        raise StepFailed("button_disabled", "the save button is off; nothing was pressed", complaints=form_complaints(page),
                         next="look at complaints and required fields, then form fill again")
    complaints, ids = form_complaints(page), form_mark_window(page)
    names_before = {button["name"] for button in form_button_rows(page) if button["element"].is_enabled()}
    if plan.get("before_press"):
        plan["before_press"]()  # (누르기 전 기록: 끊겨도 다시 누르지 않음)
    form_press_control(row["element"])
    try:
        outcome, new_complaints = (form_finish_picture(page, plan, names_before, complaints) if section_is_picture(plan)
                                   else form_wait_closed(page, ids, complaints))
        if outcome == "complained":
            page.locator(f"[{FORM_WINDOW_ATTRIBUTE}]").evaluate_all("(all, a) => all.forEach(e => e.removeAttribute(a))", FORM_WINDOW_ATTRIBUTE)
            return {"ok": True, "pressed": True, "outcome": "complained", **form_state(page, plan), "complaints": new_complaints,
                    "screenshot": screenshot(page, plan)}
        form_wait_saving(page)
        if plan.get("is_read_back_later") and outcome == "closed":
            return {"ok": True, "pressed": True, "outcome": "closed"}
        proof = form_read_back(page, plan)
        next_window = outcome == "closed" and not proof["is_read_back"] and form_window(page) is not None
        return {"ok": True, "pressed": True, "outcome": "another_window" if next_window else outcome, **proof,
                **(form_state(page, plan) if next_window else {}),
                **({} if proof["is_read_back"] else {"screenshot": screenshot(page, plan)})}
    except Exception as error:  # (누른 뒤의 어떤 오류도 다시 누르는 이유가 되지 않음)
        code = getattr(error, "code", type(error).__name__)
        return {"ok": True, "pressed": True, "outcome": "unknown", "is_read_back": False, "reason": code,
                **({"code": code} if code == "protection_check" else {})}


FORM_STEPS = {"form-open": form_open, "form-fill": form_fill, "form-press": form_press, "form-save": form_save}


def run_form(page, plan: dict) -> dict:
    try:
        check_language(page)  # (열려 있는 화면에서 이어 채우고 누르는 단계)
        return FORM_STEPS[plan["mode"]](page, plan)
    except StepFailed as failure:
        return {"ok": False, "code": failure.code, "error": str(failure), "pressed": False, **failure.details}

"""Every item of one approved set in one window: each section's list is opened once, its entries go in one after the other,
and the section is read once more from the site at the end. browser.py appends this file to page_engine.py.
plan["tell"](n, **facts) stores and shows each step; a failed item never stops the others"""

SET_ITEM_ATTEMPTS = 2  # 항목 하나를 넣는 시도 횟수
SET_STOP_CODES = ("protection_check", "paused_after_check", "not_logged_in", "page_load_ceiling", "run_cap_reached", "window_closed")  # 다음 항목도 안 될 이유만
SET_SEEN_WAIT_SECONDS = 10  # 저장 뒤 목록이 스스로 바뀌기를 기다리는 상한 (안 바뀌면 다시 엶)


def set_failure(page, plan: dict, code: str, error: str, details: dict) -> dict:
    """What the agent needs to repair one item: the open form's labels and buttons, and one picture"""
    state = form_state(page, plan)
    return {"status": "failed", "code": code, "error": error, "labels": [field["label"] for field in state["fields"]][:20], "buttons": state["buttons"][:20],
            **{name: details[name] for name in ("boxes", "missing", "complaints", "role", "shown_value", "offered", "suggestions") if details.get(name)},
            "screenshot": screenshot(page, {**plan, "screenshot": plan["screenshot"].replace(".png", f"-{plan['n']}.png")})}


def set_try(page, plan: dict, work, item: dict) -> dict:
    """One try of one item. Pressed and not seen is `unknown`; everything before the press may be tried again"""
    refused = plan["load_refusal"]()
    if refused:
        raise StepFailed(refused["code"], refused["error"], next=refused["next"])
    pressed = []
    item_plan = {**plan, "n": item["n"], "names": item.get("names") or {},
                 "before_press": lambda: (pressed.append(True), plan["tell"](item["n"], status="unknown"))}
    try:
        return work(page, item_plan, item)
    except StepFailed as failure:
        if failure.code in SET_STOP_CODES:
            raise
        facts = set_failure(page, item_plan, failure.code, str(failure), failure.details)
    except Exception as error:  # (브라우저 오류 하나가 나머지 항목을 막지 않음)
        if page.is_closed():
            raise StepFailed("window_closed", "the window was closed", next="profile set --resume opens it again") from error
        check_login(page)
        facts = set_failure(page, item_plan, type(error).__name__, str(error).splitlines()[0][:200], {})
    return {**facts, "status": "unknown"} if pressed else facts


def set_item(page, plan: dict, work, item: dict, start_again) -> str:
    """Try, start the section again, try once more. Answers the status"""
    for attempt in range(SET_ITEM_ATTEMPTS):
        started = time.time()
        facts = set_try(page, plan, work, item)
        if facts["status"] != "failed":
            break
        start_again()
    plan["tell"](item["n"], seconds=round(time.time() - started, 1), tries=attempt + 1, **facts)
    if facts.get("code") == "form_not_open_yet" and not item.get("change"):  # (이 섹션이 안 열림: 남은 항목마다 되풀이하지 않음)
        raise StepFailed(facts["code"], facts["error"])
    return facts["status"]


def set_list_entry(page, plan: dict, item: dict) -> dict:
    """One new entry of a list: its form, every value, save, seen in the list"""
    plan.update(values=item["values"], is_read_back_later=True, entries_before=[])
    if form_window(page) is not None or not (form_is_on_list(page, plan["section"]) or plan.get("list_way") == "pencil"):
        form_reach_list(page, plan)
    count = form_count_entry(page, plan["section"], item["values"])
    if form_reach_new(page, plan) is None:
        raise StepFailed("form_not_open_yet", "no button of this section opened a form")
    form_stamp(page, plan)
    form_type_entry(page, plan)
    saved = form_save_checked(page, plan)
    if saved["outcome"] == "complained":
        return set_failure(page, plan, "not_saved_yet", "LinkedIn did not accept this entry; nothing was saved", saved)
    is_seen = not plan["set"].get("is_list_still") and form_until(page, lambda: form_count_entry(page, plan["section"], item["values"]) > count, SET_SEEN_WAIT_SECONDS)
    if not is_seen:
        form_reach_list(page, plan)
        is_seen = form_count_entry(page, plan["section"], item["values"]) > count
        plan["set"]["is_list_still"] = is_seen  # (이 목록은 다시 열어야 바뀜: 다음 항목은 기다리지 않음)
    return {"status": "saved"} if is_seen else {"status": "unknown", "code": "result_unknown", "error": "the save button was pressed but the entry is not on the list"}


def set_change_entry(page, plan: dict, item: dict) -> dict:
    """New values into one entry that is there, found by its present title; every other field stays as it is"""
    title, main_role = normalize(item["change"]), plan["section"]["main_role"]
    plan.update(values=item["values"], change=title, is_read_back_later=True, entries_before=[], placed={}, complaints_seen=[])
    if form_window(page) is not None or not form_is_on_list(page, plan["section"]):
        form_reach_list(page, plan)
    pencil = form_entry_button(page, title, FORM_EDIT_BUTTON_PATTERN)
    if pencil is None:
        raise StepFailed("button_not_found", "no edit button belongs to this entry")
    form_press_control(pencil)
    if not form_wait_open(page):
        raise StepFailed("form_not_open_yet", "the edit button of this entry opened no form")
    shown = form_shown(form_fields(page))
    if title not in [form_plain(value) for value in shown.values()]:
        raise StepFailed("entry_mismatch", "the form that opened is not clearly this entry; nothing was typed")
    form_stamp(page, plan)
    waiting = dict(item["values"])
    form_put_roles(page, plan, waiting)
    if "image" in waiting:
        form_put_picture(page, plan, waiting)
    if waiting:
        raise form_unclear(page, plan, "fields_unclear", f"no field fits {', '.join(waiting)}", missing=list(waiting))
    was = {role: shown.get(place["key"], "") for role, place in plan["placed"].items()}
    if "image" not in item["values"] and all(form_plain(was[role]) == form_plain(place["value"]) for role, place in plan["placed"].items()):
        form_reach_list(page, plan)  # (이미 그 값: 저장하지 않고 닫음)
        return {"status": "already_there"}
    if item["status"] == "unknown":  # (누른 뒤 결과를 모르던 변경: 보기만 하고 다시 저장하지 않음)
        form_reach_list(page, plan)
        return {"status": "unknown", "code": "entry_unknown", "error": "the last save of this entry was not proven and the form does not show it"}
    saved = form_save_checked(page, plan)
    if saved["outcome"] == "complained":
        return set_failure(page, plan, "not_saved_yet", "LinkedIn did not accept this entry; nothing was saved", saved)
    wanted = normalize(str(item["values"].get(main_role, title)))
    is_shown = lambda: form_window(page) is None and form_count_title(page, wanted) > 0  # noqa: E731
    if plan["set"].get("is_list_still") or not form_until(page, is_shown, SET_SEEN_WAIT_SECONDS):
        form_reach_list(page, plan)
        plan["set"]["is_list_still"] = form_count_title(page, wanted) > 0
    if not form_count_title(page, wanted):
        return {"status": "unknown", "code": "result_unknown", "error": "the save button was pressed but the list does not show the new title", "was": was}
    if set(item["values"]) == {"image"}:  # (제목은 전부터 있던 것: 그림만 바꾼 것은 목록으로 증명되지 않음)
        return {"status": "unknown", "code": "picture_not_proven", "was": was,
                "error": "Save was pressed but the new picture cannot be read back: look at the card"}
    return {"status": "saved", "was": was}


def set_is_changed(page, plan: dict, item: dict) -> bool:
    """Read back: the new title on the list, and a new description there or, when the list does not show it, in the form"""
    values, main_role = item["values"], plan["section"]["main_role"]
    title = normalize(str(values.get(main_role, item["change"])))
    if not form_count_title(page, title):
        return False
    text = normalize(str(values.get("description", "")))
    if not text or text in normalize(page.inner_text("body")):  # (목록이 잘라 보여 주면 폼을 열어 전체를 비교)
        return True
    pencil = form_entry_button(page, title, FORM_EDIT_BUTTON_PATTERN)
    if pencil is None:
        return False
    form_press_control(pencil)
    is_there = form_wait_open(page) and text in [form_plain(value) for value in form_shown(form_fields(page)).values()]
    form_reach_list(page, plan)
    return is_there


def set_change_status(page, plan: dict, item: dict) -> dict | None:
    """What can be said from the list alone, without opening the entry; None when it has to be opened"""
    old, new = normalize(item["change"]), normalize(str(item["values"].get(plan["section"]["main_role"], item["change"])))
    there = form_count_title(page, old)
    if old != new and not there and form_count_title(page, new):
        is_same = set_is_changed(page, plan, item)  # (제목만 맞고 설명이 다를 수 있음)
        if not is_same:
            return {"status": "failed", "code": "entry_not_same", "error": f"an entry is named {new!r} but its description is not the approved one"}
        return {"status": "saved" if item["status"] == "unknown" else "already_there"}
    if there != 1:
        return {"status": "failed", "code": "entry_not_unique" if there else "entry_not_found", "error": f"{there} entries show exactly {old!r}",
                "labels": form_titles(page)[:20]}
    return None  # (결과를 모르던 변경도 다시 열어 봄: 값이 이미 그대로면 저장하지 않음)


def set_changes(page, plan: dict, items: list[dict], start_again) -> None:
    """Every change of one list, then one look at all of them"""
    todo = []
    for item in items:
        known = set_change_status(page, plan, item)
        if known:
            plan["tell"](item["n"], seconds=0, **known)
        else:
            todo.append(item)
    done = [item for item in todo if set_item(page, plan, set_change_entry, item, start_again) == "saved"
            and set(item["values"]) != {"image"}]
    if done:
        start_again()
    for item in done:
        if not set_is_changed(page, plan, item):
            plan["tell"](item["n"], status="unknown", code="result_unknown", error="the new values are not seen after loading the list again")


def set_list_section(page, plan: dict, items: list[dict]) -> dict:
    """Open the list once > skip what is there > enter the rest > read the list once more"""
    count_of = lambda item: form_count_entry(page, plan["section"], item["values"])  # noqa: E731
    start_again = lambda: form_reach_list(page, plan)  # noqa: E731
    start_again()
    changes, items = [item for item in items if item.get("change")], [item for item in items if not item.get("change")]
    if changes:
        set_changes(page, plan, changes, start_again)
    todo = []
    for item in items:
        if count_of(item):
            plan["tell"](item["n"], status="saved" if item["status"] == "unknown" else "already_there", seconds=0)
        elif item["status"] == "unknown":  # (누른 뒤 결과를 모르던 항목: 사람이 확인하기 전에는 다시 넣지 않음)
            plan["tell"](item["n"], status="unknown", code="entry_unknown", error="the last save of this entry was not proven and it is not on the list", seconds=0)
        else:
            todo.append(item)
    done = [item for item in (reversed(todo) if plan["order"] == "newest_first" else todo)
            if set_item(page, plan, set_list_entry, item, start_again) == "saved"]
    if done:
        start_again()
    for item in done:
        if not count_of(item):
            plan["tell"](item["n"], status="unknown", code="result_unknown", error="the entry is not on the list after loading it again")
    return {"titles": form_titles(page), "list_way": plan.get("list_way")}


def set_banner(page, plan: dict, item: dict) -> dict:
    """The picture into LinkedIn's editor, saved, and another picture seen on the profile"""
    plan["file"] = item["values"]["image"]
    opened = form_open(page, {**plan, "is_account_checked": True})
    if not opened.get("is_form_open") or opened.get("file_problem"):
        raise StepFailed("no_file_field" if opened.get("file_problem") else "form_not_open_yet", opened.get("file_problem") or "no button of this section opened a form")
    plan.update(shown=form_shown(opened["fields"]), picked=[], changed={}, banner_before=opened["banner_before"], picture_marks=opened["picture_marks"], entries_before=[])
    saved = form_save(page, plan)
    if saved["outcome"] == "complained":
        return set_failure(page, plan, "not_saved_yet", "LinkedIn did not accept the picture; nothing was saved", saved)
    facts = {"kept_file": opened["kept_file"], "banner_before": opened["banner_before"]}
    if saved.get("is_read_back"):
        return {"status": "saved", "banner_key": saved["banner_key"], **facts}
    return {"status": "unknown", "code": "result_unknown", "error": "the save button was pressed but the profile shows no other banner", **facts}


def set_banner_section(page, plan: dict, items: list[dict]) -> dict:
    for item in items:
        known = item.get("known_banner_key")
        if known and known == form_shown_banner(page, plan):
            plan["tell"](item["n"], status="already_there", seconds=0)
        elif item["status"] == "unknown":
            plan["tell"](item["n"], status="unknown", code="entry_unknown", error="the last save of the banner was not proven", seconds=0)
        else:
            set_item(page, plan, set_banner, item, lambda: form_go(page, plan, OWN_PROFILE_PATH))
    return {}


def set_text_plan(plan: dict, item: dict) -> dict:
    """The box is found by its label, else by the text shown before the yes; an empty one tells nothing.
    A label named with --names goes in place of the recipe's: the changed-since-preview check stays,
    and without an old text to compare with, only an empty named box is filled"""
    named = (item.get("names") or {}).get(item["section"])
    steps = [{**step, "needs_text": True, **({"names": [named], "named": named} if named else {})} for step in item["text_plan"]["steps"]]
    return {**item["text_plan"], "steps": steps, "base": plan["base"], "is_box_named": bool(named)}


def set_text(page, plan: dict, item: dict) -> dict:
    """Headline or About: fill, compare with the text shown before the yes, save once, read back"""
    name = item["section"]
    result = enter_profile_text(page, {**set_text_plan(plan, item), "before_press": plan["before_press"]})
    if result["code"] == "already_there":
        return {"status": "already_there"}
    if result["ok"]:
        return {"status": "saved", "was": {name: result["before"]}}
    if result["pressed"]:
        return {"status": "unknown", "code": "result_unknown", "error": "the save button was pressed but the new text is not proven"}
    boxes = listed_boxes(page) if result["code"] in ("selector_drift", "ambiguous") else []
    raise StepFailed(result["code"], result.get("error") or {
        "changed_since_preview": f"the {name} changed after it was shown; nothing was saved"}.get(result["code"], "nothing was saved"), boxes=boxes, shown_value=result.get("shown_value"))


def set_text_look(page, plan: dict, item: dict) -> dict:
    """After an unproven save: only look. The new text is given as the known one, so anything else stops before Save"""
    name = item["section"]
    result = enter_profile_text(page, {**set_text_plan(plan, item), "known": {name: item["values"][name]}})
    if result["code"] == "already_there":
        return {"status": "saved"}
    return {"status": "unknown", "code": "entry_unknown", "error": "the last save of this text was not proven and the form does not show it"}


def set_text_section(page, plan: dict, items: list[dict]) -> dict:
    for item in items:
        if item["status"] == "unknown":
            plan["tell"](item["n"], seconds=0, **set_text_look(page, plan, item))
        else:
            set_item(page, plan, set_text, item, lambda: None)
    return {}


def form_set_all(page, plan: dict) -> dict:
    """The whole set. Stops only for a sign-in, a security check or the page-load ceiling; what is done stays stored"""
    refusal = member_refusal(page, plan)
    if refusal:
        return refusal
    page.on("filechooser", lambda chooser: None)
    sections, stop = {}, {}
    for name in dict.fromkeys(item["section"] for item in plan["items"]):
        items = [{**item, "status": plan["status_of"](item["n"])} for item in plan["items"] if item["section"] == name]
        items = [item for item in items if item["status"] not in ("saved", "already_there")]  # (로그인 뒤 다시 시작한 경우)
        if not items:
            continue
        part = {**plan, "section": {"read_back": "list", **plan["sections"][name]}, "is_account_checked": True, "set": {},
                "list_way": plan["ways"].get(name, {}).get("list_way"), "order": plan["ways"].get(name, {}).get("order") or plan["sections"][name].get("order")}
        try:
            check_login(page)
            run_section = set_text_section if "text_plan" in items[0] else set_banner_section if name == "banner" else set_list_section
            sections[name] = run_section(page, part, items)
        except StepFailed as failure:
            if failure.code in SET_STOP_CODES:
                stop = {"code": failure.code, "error": str(failure), **({"next": failure.details["next"]} if failure.details.get("next") else {})}
                break
            for item in items:  # (섹션 자체가 열리지 않음: 다음 섹션으로)
                if plan["status_of"](item["n"]) == "pending":
                    plan["tell"](item["n"], status="failed", code=failure.code, error=str(failure), seconds=0)
    return {"ok": not stop, "sections": sections, **stop}


FORM_STEPS["form-set"] = form_set_all

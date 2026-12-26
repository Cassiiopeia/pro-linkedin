"""One entry of an approved set: its values into LinkedIn's windows, the last look before saving, and taking an entry out again.
browser.py appends this file to page_engine.py. Only values with a yes are typed; a step that is not clear goes back to the agent before saving"""

FORM_BUTTON_ENABLE_WAIT_SECONDS = 10  # 단추가 켜지기를 기다리는 상한
FORM_PRESS_CHANGE_WAIT_SECONDS = 3  # 누른 뒤 화면 변화 상한
FORM_STEPS_MAX = 5  # 링크 추가 > 주소 > 추가 > 제목·설명처럼 이어지는 창의 상한
FORM_TRY_AGAIN_WORDS = re.compile(r"^(try again|retry|다시 시도.{0,6}|재시도)$", re.IGNORECASE)
FORM_TRY_AGAIN_SECONDS = (1, 4)  # 다시 누르기 전의 쉼, 횟수만큼 시도
FORM_STEP_WAIT_SECONDS = 20  # 주소의 미리보기를 LinkedIn 이 가져오는 시간


def form_labelled(fields: list[dict], words: str) -> list[dict]:
    pattern = re.compile(words, re.IGNORECASE)
    return [f for f in fields if pattern.search(f["label"]) or f.get("group") and pattern.search(f"{f['group']} {f['label']}")]


def form_twin_field(fields: list[dict], role: dict) -> list[dict]:
    """Two fields with one label (Month, Month): the first is the start, the last the end. A lone one is never taken for the end"""
    for n, words in enumerate(role["words"]):
        found = form_labelled(fields, words)
        if found and (n == 0 or role["pick"] == "first" or len(found) > 1):
            return [found[0] if role["pick"] == "first" else found[-1]]
    return []


def form_role_fields(fields: list[dict], roles: dict, values: dict, names: dict) -> dict:
    """role > field. The agent's own naming first, then the words of the role; a role that fits several fields takes a labelled one"""
    found, taken = {}, set()
    fields = [f for f in fields if not f.get("is_network_notice")]
    for role in [name for name in values if name != "image"]:
        words, free = roles.get(role, re.escape(role)), [f for f in fields if f["id"] not in taken]
        if names.get(role):
            fitting = form_field_named(free, names[role])
        elif isinstance(words, dict):
            fitting = form_twin_field(fields, words)
        else:
            pattern = re.compile(words, re.IGNORECASE)
            fitting = form_labelled(free, words) or [f for f in free if pattern.search(f.get("placeholder", "")) or pattern.search(f.get("nearby", ""))]
            fitting = [f for f in fitting if pattern.fullmatch(f["label"])] or fitting
        if len(fitting) == 1 or (fitting and fitting[0]["kind"] != "file" and len({f["label"] for f in fitting}) == len(fitting)):
            found[role] = fitting[0]
            taken.add(fitting[0]["id"])
    return found


def form_unclear(page, plan: dict, code: str, message: str, **details) -> StepFailed:
    state = form_state(page, plan)
    return StepFailed(code, message, **{**state, "fields": [{k: v for k, v in f.items() if k != "key"} for f in state["fields"]], **details})


def form_further_button(page, plan: dict, pressed: list[str]) -> dict | None:
    """The next button that only leads on: the kind of entry (a link), then Add or Next. Never the one that saves"""
    rows = [row for row in form_button_rows(page) if row["name"] not in pressed and not FORM_FORBIDDEN_WORDS.search(row["name"])]
    for words in plan["section"].get("further", []):
        found = [row for row in rows if re.search(words, row["name"], re.IGNORECASE)]
        if found:
            return found[0]
    return None


def form_wait_enabled(page, element, seconds: int = FORM_BUTTON_ENABLE_WAIT_SECONDS) -> bool:
    return form_until(page, element.is_enabled, seconds)


def form_wait_change(page, plan: dict, before: tuple) -> bool:
    """Wait for other fields or buttons than before, then until they stay the same"""
    deadline, last, started = time.time() + FORM_STEP_WAIT_SECONDS, None, time.time()
    while time.time() < deadline:
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS * 2)
        check_login(page)
        now = ([f["key"] for f in form_fields(page)], form_buttons(page))
        if now != before and now == last and (now[0] or time.time() - started > 3):  # (창이 먼저, 칸은 나중에)
            return True
        last = now
        if [text for text in form_complaints(page) if text not in plan["complaints_seen"]]:
            return False
    return False


def form_try_again(page, plan: dict) -> bool:
    """LinkedIn sometimes cannot load the page behind a link and offers Try again: pressed a few times. True when the form goes on"""
    for seconds in (*FORM_TRY_AGAIN_SECONDS, None):
        again = next((row for row in form_button_rows(page) if FORM_TRY_AGAIN_WORDS.match(row["name"])), None)
        if again is None:
            return True
        if seconds is None:
            raise form_unclear(page, plan, "link_not_loaded", "LinkedIn could not load a preview for this link; nothing was saved")
        page.wait_for_timeout(seconds * 1000)
        before = ([f["key"] for f in form_fields(page)], form_buttons(page))
        form_press_control(again["element"])
        form_until(page, lambda: ([f["key"] for f in form_fields(page)], form_buttons(page)) != before, FORM_PRESS_CHANGE_WAIT_SECONDS)  # (누르면 버튼이 잠시 사라짐)
        form_until(page, lambda: any(FORM_TRY_AGAIN_WORDS.match(name) for name in form_buttons(page)) or form_fields_fit(page, plan), FORM_STEP_WAIT_SECONDS)


def form_fields_fit(page, plan: dict) -> bool:
    """A field for a value that is still to be typed is there"""
    waiting = {role: value for role, value in plan["values"].items() if role not in plan["placed"]}
    return bool(form_role_fields(form_fields(page), plan["section"]["roles"], waiting, plan["names"]))


def form_put_roles(page, plan: dict, waiting: dict) -> None:
    """Fill every role this window has a field for, in the order of the recipe; what is done leaves `waiting`.
    Looked at again while something went in: one value may bring the field of another (no longer there > end date)"""
    if form_window(page) is None and "/edit/" not in urlsplit(page.url).path:
        return  # (창이 없을 때 보이는 칸은 검색 칸 같은 페이지의 것)
    roles, count = plan["section"]["roles"], len(waiting) + 1
    while waiting and len(waiting) < count:
        count = len(waiting)
        for role in sorted(waiting, key=lambda name: list(roles).index(name) if name in roles else len(roles)):
            place = form_role_fields(form_fields(page), roles, waiting, plan["names"]).get(role)
            if place is None:
                continue
            answer = form_set(page, place, waiting[role])
            if answer.get("problem"):
                raise form_unclear(page, plan, "value_not_taken", f"{role}: {answer['problem']}", role=role, **{k: v for k, v in answer.items() if k != "problem"})
            wanted = waiting.pop(role)
            plan["placed"][role] = {"key": place["key"], "value": wanted, "picked": answer.get("picked")}
            if isinstance(wanted, bool):
                page.wait_for_timeout(FORM_LOOK_MILLISECONDS * 2)  # (켜고 끄면 다른 칸이 생기거나 사라짐)


def form_put_picture(page, plan: dict, waiting: dict) -> None:
    """The approved picture of this entry instead of the one LinkedIn took; a crop window on top of the form is confirmed"""
    path = waiting.pop("image")
    marks, titles = form_picture_marks(page), {p["key"] for p in plan["placed"].values()}
    plan["file"] = path
    form_put_file(page, plan)
    deadline = time.time() + STEP_WAIT_SECONDS
    while time.time() < deadline:
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS * 2)
        is_on_top = not titles & set(form_shown(form_fields(page)))  # (폼 위에 뜬 그림 창: 여기의 저장은 폼을 저장하지 않음)
        button = form_save_button(page, {**plan, "button": None}) if is_on_top else None
        if button and button["element"].is_enabled():
            form_press_control(button["element"])
        elif not is_on_top and form_picture_marks(page) != marks:
            return
    raise form_unclear(page, plan, "picture_not_shown", "the form does not show the approved picture; nothing was saved")


def form_type_entry(page, plan: dict) -> None:
    """Each value into its field, window after window, until the form can be saved"""
    waiting, pressed, plan["placed"] = dict(plan["values"]), [], {}
    plan["complaints_seen"] = form_complaints(page)
    for _ in range(FORM_STEPS_MAX):
        form_put_roles(page, plan, waiting)
        if set(waiting) == {"image"} and form_save_button(page, plan):
            form_put_picture(page, plan, waiting)
        if not waiting and form_save_button(page, plan):
            break
        button = form_further_button(page, plan, pressed)
        if button is None:
            raise form_unclear(page, plan, "fields_unclear", f"no field fits {', '.join(waiting) or 'saving'}", missing=list(waiting))
        before = ([f["key"] for f in form_fields(page)], form_buttons(page))
        if not form_wait_enabled(page, button["element"]):
            raise form_unclear(page, plan, "fields_unclear", f"{button['name']!r} stays off: no field took {', '.join(waiting)}", missing=list(waiting))
        pressed.append(button["name"])
        form_press_control(button["element"])
        has_changed = form_wait_change(page, plan, before) and form_try_again(page, plan)
        if not has_changed:
            raise form_unclear(page, plan, "no_next_step", f"nothing new after {button['name']!r}")
    else:
        raise form_unclear(page, plan, "fields_unclear", "the form has more windows than expected", missing=list(waiting))


FORM_DELETE_WORDS = re.compile(r"^(delete|remove|삭제|제거)( .*)?$|(삭제|제거)$", re.IGNORECASE)
# 그 글이 든 항목 하나만 감싸는 상자 안의 버튼 (다른 항목의 버튼은 절대 고르지 않음)
FORM_ENTRY_BUTTON_SCRIPT = """(all, [title, words]) => {
  const clean = t => (t || '').replace(/\\s+/g, ' ').trim();
  const name = e => clean(e.getAttribute('aria-label') || e.innerText || e.getAttribute('title'));
  const wanted = new RegExp(words, 'i');
  const fitting = all.map((e, n) => [e, n]).filter(([e]) => e.getClientRects().length && wanted.test(name(e)));
  const hasTitle = box => box.innerText.split('\\n').some(line => clean(line) === title);
  return fitting.filter(([e]) => {
    for (let box = e.parentElement; box && box !== document.body; box = box.parentElement)
      if (hasTitle(box)) return fitting.filter(([other]) => other !== e && name(other) === name(e) && box.contains(other)).length === 0;
    return false;
  }).map(([, n]) => n);
}"""


def form_names_entry(name: str, title: str) -> bool:
    """The button's name is a verb and this title, nothing else. Long names arrive cut off"""
    rest = re.sub(r"^(edit|delete|remove)\s+|\s*(수정|편집|삭제|제거)$", "", normalize(name), flags=re.IGNORECASE)
    return rest == title or len(name) >= FORM_NAME_CHARS and title.startswith(rest)


def form_entry_button(page, title: str, words: str):
    """The one button of this kind that belongs to the entry with exactly this line"""
    place = form_window(page) or page.locator("body")
    named = [row for row in form_button_rows(page) if re.search(words, row["name"], re.IGNORECASE) and form_names_entry(row["name"], title)]
    if len(named) == 1:  # ("Delete TITLE": 이름이 항목까지 가리킴)
        return named[0]["element"]
    found = place.locator(FORM_BUTTONS).evaluate_all(FORM_ENTRY_BUTTON_SCRIPT, [title, words])
    return place.locator(FORM_BUTTONS).nth(found[0]) if len(found) == 1 else None


def form_remove(page, plan: dict) -> dict:
    """Delete one entry named by its exact line: its own Delete, or Delete inside its edit form, then the confirmation"""
    refusal = member_refusal(page, plan)
    if refusal:
        return refusal
    form_reach_list(page, plan)
    title, way = normalize(plan["title"]), {"list_way": plan.get("list_way")}
    count = form_count_title(page, title)
    if count != 1:
        raise StepFailed("entry_not_unique" if count else "entry_not_found", f"{count} entries show exactly {title!r}; nothing was pressed",
                         titles=[line for line in form_titles(page) if len(line) > 3][:40])
    button = form_entry_button(page, title, r"^(delete|remove)\b|삭제|제거")
    if button is None:
        pencil = form_entry_button(page, title, r"^edit\b|수정|편집")
        if pencil is None:
            raise StepFailed("button_not_found", "no delete or edit button belongs to this entry", buttons=form_buttons(page))
        form_press_control(pencil)
        form_wait_open(page)
        values = [form_plain(value) for value in form_shown(form_fields(page)).values()]
        rows = [row for row in form_button_rows(page) if FORM_DELETE_WORDS.match(row["name"])]
        if title not in values or len(rows) != 1:
            raise StepFailed("entry_mismatch", "the form that opened is not clearly this entry; nothing was pressed", buttons=form_buttons(page))
        button = rows[0]["element"]
    windows = len(visible(page.locator(DIALOG_SELECTOR)))
    plan["before_press"]()
    form_press_control(button)
    if form_until(page, lambda: len(visible(page.locator(DIALOG_SELECTOR))) > windows or form_count_title(page, title) == 0, FORM_PRESS_CHANGE_WAIT_SECONDS) and len(visible(page.locator(DIALOG_SELECTOR))) > windows:
        rows = [row for row in form_button_rows(page) if FORM_DELETE_WORDS.match(row["name"])]
        if len(rows) == 1:
            form_press_control(rows[0]["element"])
    form_until(page, lambda: form_window(page) is None and form_count_title(page, title) == 0, FORM_WAIT_SECONDS)
    form_wait_saving(page)
    other = page.context.new_page()
    try:
        form_reach_list(other, plan)
        is_gone = form_count_title(other, title) == 0
    finally:
        other.close()
    return {"ok": True, "pressed": True, "is_read_back": is_gone, **way}


def form_put_back(page, plan: dict) -> dict:
    """The page's own preview may arrive late and replace a typed value: such a value is typed once more. Answers what the form shows"""
    shown = form_shown(form_fields(page))
    for place in plan["placed"].values():
        key, value = place["key"], place["value"]
        if key in shown and not place["picked"] and isinstance(value, str) and " | text | " in key + " " and form_plain(shown[key]) != normalize(value):
            form_set(page, form_field_named(form_fields(page), key)[0], value)
    return form_shown(form_fields(page))


def form_save_checked(page, plan: dict) -> dict:
    """Last look before the press: every value still stands as approved and nothing is cut off"""
    form_quiet_notices(page, [])
    shown = form_put_back(page, plan)
    for role, place in plan["placed"].items():
        if place["picked"] or place["key"] not in shown or isinstance(place["value"], bool) or " | file | " in place["key"]:
            continue
        if form_plain(shown[place["key"]]) != normalize(str(place["value"])) and " | select | " not in place["key"]:
            raise form_unclear(page, plan, "values_differ", f"{role} does not show the approved text", role=role, shown_value=shown[place["key"]])
    plan.update(shown=shown, picked=[], changed={p["key"]: shown[p["key"]] for p in plan["placed"].values() if p["key"] in shown and " | file | " not in p["key"]},
                proof_line=normalize(str(plan["values"].get(plan["section"]["main_role"], plan.get("change")))))
    return form_save(page, plan)


FORM_STEPS["form-remove"] = form_remove

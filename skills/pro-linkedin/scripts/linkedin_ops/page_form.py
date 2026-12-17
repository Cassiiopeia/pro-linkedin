"""Open, fill and save any profile form in the open window; each call is one step and the form stays open in between.
browser.py appends this file to page_engine.py. Refused here: another account, a page that changed after the yes, a second press"""

FORM_STAMP_ATTRIBUTE = "data-pl-form"
FORM_WINDOW_ATTRIBUTE = "data-pl-form-window"
FORM_WAIT_SECONDS = 8
FORM_SAVE_WAIT_SECONDS = 20
FORM_BUTTONS_SHOWN = 40
FORM_ADD_SECTION_WORDS = r"^add (profile )?section|^add to profile|프로필 섹션 추가|섹션 추가|프로필 항목 추가"
FORM_OPENER_TRIES = 2
FORM_ROW_CHARS = 160
FORM_FILE_PRESSES = 4  # 파일 선택 창까지 누르는 버튼 수의 상한 (연필 > 사진 변경 > 업로드)
FORM_BUTTONS = "button, [role=button], [role=menuitem], a[href]"
FORM_COMPLAINTS = ("[role=alert], [class*=error i], [class*=invalid-feedback i], "
                   "[id*=error i]")
# 사람의 yes 없이 누르지 않는 버튼: 저장·보내기는 `form save`, 삭제와 다른 사람에게 가는 버튼은 누르지 않음
FORM_SENDING_WORDS = re.compile(r"^(save( changes)?|apply|done|add|submit|post|publish|send|confirm|저장|변경 ?사항 저장|적용|완료|추가|제출|게시|보내기|확인)$", re.IGNORECASE)
FORM_FORBIDDEN_WORDS = re.compile(r"delete|remove|deactivate|discard|^(connect|follow|message|invite)\b|삭제|제거|탈퇴|팔로우|1촌 ?(맺기|신청)|^메시지", re.IGNORECASE)

FORM_BUTTON_SCRIPT = """buttons => buttons.map((e, index) => {
  const isShown = e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const name = (e.getAttribute('aria-label') || e.innerText || e.getAttribute('title') || '').replace(/\\s+/g, ' ').trim();
  const isOut = e.closest('.msg-overlay-container,[role=listbox],header nav') !== null || e.getAttribute('aria-haspopup') === 'listbox';
  const section = e.closest('section');
  const heading = section && section.querySelector('h1,h2,h3');
  return {index, name: name.slice(0, 80), href: e.getAttribute('href') || '', isShown: isShown && !isOut && !!name,
          isSubmit: e.getAttribute('type') === 'submit', section: heading ? heading.innerText.split('\\n')[0].trim().slice(0, 40) : ''};
}).filter(b => b.isShown)"""

# Entries of a list page: the largest box around each edit control that holds no other entry
FORM_ROWS_SCRIPT = """() => {
  const controls = [...(document.querySelector('main') || document.body).querySelectorAll('a, button')].filter(e => {
    const form = (e.getAttribute('href') || '').match(/\\/edit\\/forms\\/([^/?]+)/);
    return form ? form[1] !== 'new' : /^edit\\b|수정$|편집$/i.test((e.getAttribute('aria-label') || '').trim());
  });
  const hrefId = e => ((e.getAttribute('href') || '').match(/\\/edit\\/forms\\/([^/?]+)/) || [])[1];
  const rows = {};
  controls.forEach((control, n) => {
    const id = hrefId(control) || 'row' + (n + 1);
    const isOther = e => (hrefId(e) || 'row' + (controls.indexOf(e) + 1)) !== id;
    let item = control;
    while (item.parentElement && item.parentElement !== document.body && !item.parentElement.querySelector('h1,h2')
           && !controls.some(other => item.parentElement.contains(other) && isOther(other))) item = item.parentElement;
    control.setAttribute('data-pl-form-row', id);
    rows[id] = {id, text: item.innerText.replace(/\\s*\\n\\s*/g, ' | ').trim().slice(0, 300), href: control.getAttribute('href') || ''};
  });
  return Object.values(rows);
}"""
FORM_BANNER_SCRIPT = """() => {
  const wide = [...document.querySelectorAll('main img, main [style*="background-image"]')].map(e => {
    const box = e.getBoundingClientRect();
    const style = (e.style.backgroundImage || '').match(/url\\(["']?([^"')]+)/);
    return {src: e.currentSrc || e.src || (style && style[1]) || '', top: box.top + scrollY, width: box.width, height: box.height};
  }).filter(p => p.src && p.width >= 400 && p.width / Math.max(p.height, 1) >= 2.2 && p.top < 600);
  return wide.length ? wide.sort((a, b) => a.top - b.top)[0].src : null;
}"""


def form_window(page):
    """The topmost dialog, or None when the form is the page itself"""
    shown = visible(page.locator(DIALOG_SELECTOR))
    return shown[-1] if shown else None


def form_is_open(page) -> bool:
    window = form_window(page)
    if window is not None:
        return bool(form_fields(page)) or bool(form_buttons(page))
    return "/edit/" in urlsplit(page.url).path and bool(form_fields(page))


def form_wait_open(page, seconds: int = FORM_WAIT_SECONDS) -> bool:
    """Open and settled: the number of fields stays the same for one more look"""
    deadline, before = time.time() + seconds, None
    while time.time() < deadline:
        check_login(page)
        if visible(page.locator("[role=menu]:not(.msg-overlay-container *)")):
            return False  # (폼 대신 고르는 목록이 열림)
        count = len(form_fields(page)) if form_is_open(page) else None
        if count is not None and count == before:
            return True
        before = count
        page.wait_for_timeout(500)
    return before is not None


def form_button_rows(page) -> list[dict]:
    """Buttons of an open menu, else of the form window, else of the page"""
    menus = visible(page.locator("[role=menu]:not(.msg-overlay-container *)"))
    place = menus[-1] if menus else form_window(page)
    if place is None:
        place = page.locator("main") if page.locator("main").count() else page.locator("body")
        place = place.first
    rows = place.locator(FORM_BUTTONS).evaluate_all(FORM_BUTTON_SCRIPT)
    return [{**row, "element": place.locator(FORM_BUTTONS).nth(row["index"])} for row in rows]


def form_buttons(page) -> list[str]:
    return list(dict.fromkeys(row["name"] for row in form_button_rows(page)))[:FORM_BUTTONS_SHOWN]


def form_complaints(page) -> list[str]:
    """What the page itself says is wrong"""
    said = [" ".join(element.inner_text().split()) for element in visible(scope_of(page).locator(FORM_COMPLAINTS))]
    said += [field["error"] for field in form_fields(page) if field.get("error")]
    kept = [text for text in dict.fromkeys(said) if 1 < len(text) <= 200 and not re.fullmatch(r"[\d,]+\s*/\s*[\d,]+", text)]
    return [text for text in kept if not any(text != other and text in other for other in kept)]


def form_save_button(page, plan: dict) -> dict | None:
    """The button the agent named, else the first one called like saving, else the only submit button"""
    rows = form_button_rows(page)
    for word in [plan["button"]] if plan.get("button") else plan["save_words"]:
        found = [row for row in rows if names_pattern(word).match(row["name"])]
        if found:
            return found[-1]
    submits = [row for row in rows if row["isSubmit"]]
    return submits[0] if len(submits) == 1 and not plan.get("button") else None


def form_picture(page, plan: dict) -> str | None:
    """Picture of the form window; with words to hide the masked whole view"""
    window = form_window(page)
    if window is None or plan.get("mask_words") is not None:
        return screenshot(page, plan)
    window.screenshot(path=plan["screenshot"])
    return plan["screenshot"]


def form_title(page) -> str:
    headings = visible(scope_of(page).locator("h1, h2, h3"))
    return " ".join(headings[0].inner_text().split())[:80] if headings else ""


def form_state(page, plan: dict) -> dict:
    """Everything the agent judges from"""
    button = form_save_button(page, plan)
    return {"title": form_title(page), "fields": form_fields(page), "buttons": form_buttons(page),
            "save_button": button["name"] if button else None, "complaints": form_complaints(page),
            "url_path": urlsplit(page.url).path}


def form_quiet_notices(page, allowed: list[str]) -> tuple[list[str], list[str]]:
    """Switches that tell the network about the change: (turned off now, could not be turned off)"""
    turned_off = []
    for field in form_fields(page):
        if field.get("is_network_notice") and field["value"] and field["key"] not in allowed:
            form_set_checked(page, field, False)
            turned_off.append(field["label"])
    still_on = [f["label"] for f in form_fields(page) if f.get("is_network_notice") and f["value"] and f["key"] not in allowed]
    return turned_off, still_on


def form_stamp(page, plan: dict) -> None:
    page.evaluate("([a, v]) => document.body.setAttribute(a, v)", [FORM_STAMP_ATTRIBUTE, plan["stamp"]])


def form_require_stamp(page, plan: dict) -> None:
    check_login(page)
    if page.evaluate("(a) => document.body.getAttribute(a)", FORM_STAMP_ATTRIBUTE) != plan["stamp"]:
        raise StepFailed("page_changed", "the window no longer holds this form; nothing was pressed", next="form open again")


def form_go(page, path: str) -> None:
    page.goto(urljoin(page_base(page), path), wait_until="domcontentloaded")
    check_login(page)


def page_base(page) -> str:
    parts = urlsplit(page.url)
    return f"{parts.scheme}://{parts.netloc}"


def form_rows(page) -> list[dict]:
    page.wait_for_timeout(1500)
    scroll_to_end(page)
    return page.evaluate(FORM_ROWS_SCRIPT)


def form_press_opener(page, section: dict) -> bool:
    """The section's own add or pencil button; True when a form came up"""
    rows = form_button_rows(page)
    wanted = re.compile(section["opener"], re.IGNORECASE)
    paths = [path.replace("/in/me/", "/") for path in section["forms"]]
    found = [r for r in rows if any(path.rstrip("/") in r["href"] for path in paths)] or [r for r in rows if wanted.search(r["name"])]
    if not found and section.get("opener_href"):
        found = [r for r in rows if re.search(section["opener_href"], r["href"], re.IGNORECASE)]
    found.sort(key=lambda r: re.search(r"^view\b|보기$", r["name"], re.IGNORECASE) is not None)  # (수정 버튼이 보기보다 먼저)
    is_profile = page_key(page.url) == page_key(OWN_PROFILE_PATH) and form_window(page) is None
    found = [r for r in found if not FORM_FORBIDDEN_WORDS.search(r["name"]) and not (is_profile and FORM_SENDING_WORDS.match(r["name"]))]
    before = form_buttons(page)
    for row in found[:FORM_OPENER_TRIES]:
        row["element"].click()
        if form_wait_open(page) or form_menu_came(page, section, before):
            return True
    return False


def form_menu_came(page, section: dict, before: list[str]) -> bool:
    """The button opened a choice instead of a form (add a post, a link, a picture)"""
    new = [name for name in form_buttons(page) if name not in before]
    return any(re.search(words, name, re.IGNORECASE) for words in section.get("further", []) for name in new)


def form_reach_new(page, plan: dict) -> str | None:
    """Direct address > button on the section's list > button on the profile. Answers how it opened"""
    section = plan["section"]
    for path in [] if plan.get("known_way") == "button" else section["forms"]:
        form_go(page, path)
        if form_wait_open(page):
            return path
    if section["forms"] and section.get("list"):
        form_reach_list(page, plan)
    if form_press_opener(page, section):
        return "button"
    if page_key(page.url) != page_key(OWN_PROFILE_PATH):
        form_go(page, OWN_PROFILE_PATH)
        page.wait_for_timeout(1500)
        scroll_to_end(page)
        if form_press_opener(page, section):
            return "button"
    return "button" if form_add_section(page, section) else None


def form_add_section(page, section: dict) -> bool:
    """A section that is not on the profile yet: Add profile section > its group > its own line"""
    for words in (FORM_ADD_SECTION_WORDS, section.get("add_group")):
        found = [r for r in form_button_rows(page) if words and re.search(words, r["name"], re.IGNORECASE)]
        if found:
            found[0]["element"].click()
            page.wait_for_timeout(1500)
        if found and form_press_opener(page, section):
            return True
    return False


def form_reach_entry(page, plan: dict, rows: list[dict]) -> str | None:
    """The form of one existing entry, named by its id or by words of its row"""
    word = normalize(plan["entry"]).casefold()
    found = [row for row in rows if row["id"] == plan["entry"]] or [
        row for row in rows if word in [line.strip().casefold() for line in row["text"].split("|")]] or [
        row for row in rows if word in row["text"].casefold()]
    if len(found) != 1:
        raise StepFailed("entry_not_unique" if found else "entry_not_found", f"{len(found)} entries match {plan['entry']!r}",
                         entries=[{"id": r["id"], "text": r["text"]} for r in found or rows],
                         next="form open the section again with --entry and the id of the meant entry")
    plan["entry_id"] = found[0]["id"]
    page.locator(f"[data-pl-form-row='{found[0]['id']}']").first.click()
    if form_wait_open(page):
        return found[0]["href"] or "button"
    if found[0]["href"]:
        form_go(page, found[0]["href"])
        if form_wait_open(page):
            return found[0]["href"]
    return None


def form_keep_banner(page, plan: dict) -> tuple[str | None, str | None]:
    """(address of the banner shown now, file it was kept in) so that the change can be taken back"""
    if not urlsplit(page.url).path.startswith("/in/") or "/edit/" in page.url:
        form_go(page, OWN_PROFILE_PATH)
    page.wait_for_timeout(1500)
    source = page.evaluate(FORM_BANNER_SCRIPT)
    answer = page.context.request.get(source) if source else None
    if answer is None or not answer.ok:
        return source, None
    picture = answer.body()
    file = Path(plan["keep_banner"]).with_suffix(".png" if picture.startswith(b"\x89PNG") else ".jpg")  # (다시 올릴 때 확장자 필요)
    file.write_bytes(picture)
    return source, str(file)


def form_picture_key(source: str | None) -> str:
    """Which picture an address shows: the signature and size in LinkedIn's addresses change with every load"""
    found = re.search(r"/dms/image/(?:v\d+/)?([^/]+)/", source or "")
    return found.group(1) if found else (source or "").split("?")[0]


def form_put_file(page, plan: dict) -> None:
    """Into the window's own file field, else through the button that opens the file picker; never into a field outside it"""
    choosers, pressed = [], set()
    page.on("filechooser", choosers.append)
    for _ in range(FORM_FILE_PRESSES):
        window = form_window(page)
        inputs = window.locator("input[type=file]") if window is not None else None
        if inputs is not None and inputs.count():
            inputs.last.set_input_files(plan["file"])
            return
        rows = [row for row in form_button_rows(page) if row["name"] not in pressed and not FORM_FORBIDDEN_WORDS.search(row["name"])]
        wanted = next((row for words in plan["section"]["file_buttons"] for row in rows if re.search(words, row["name"], re.IGNORECASE)), None)
        if wanted is None:
            break
        pressed.add(wanted["name"])
        wanted["element"].click()
        page.wait_for_timeout(1500)
        if choosers:
            choosers[0].set_files(plan["file"])
            return
    raise StepFailed("no_file_field", "no button or field for the file was found; nothing was changed", **form_state(page, plan),
                     next="form press \"NAME\" --file PATH with the button in buttons that takes a picture")


def form_picture_marks(page) -> list[str]:
    """Addresses of the pictures picked in this window: another file picked later gets another address"""
    return scope_of(page).locator("img[src^='blob:'], img[src^='data:']").evaluate_all("all => all.map(e => e.src.slice(0, 200))")


def form_wait_picture(page, plan: dict) -> bool:
    """The page shows the file and offers a button that keeps it"""
    deadline = time.time() + STEP_WAIT_SECONDS
    while time.time() < deadline:
        page.wait_for_timeout(700)
        button = form_save_button(page, plan)
        if button and button["element"].is_enabled() and visible(scope_of(page).locator(PREVIEW_SELECTOR + ", img")):
            return True
    return False


def form_reach_list(page, plan: dict) -> list[dict]:
    """Entries of the section. Where its address only answers with the profile, the section's pencil there leads to them"""
    section = plan["section"]
    is_on_profile = urlsplit(page.url).path.rstrip("/").count("/") == 2 and urlsplit(page.url).path.startswith("/in/")
    if plan.get("list_way") != "pencil" or not is_on_profile:
        page.goto(plan["base"] + (OWN_PROFILE_PATH if plan.get("list_way") == "pencil" else section["list"]), wait_until="domcontentloaded")
        check_login(page)
    rows = form_rows(page)
    if page_key(page.url) == page_key(section["list"]):
        plan["list_way"] = "address"
        return rows
    plan["list_way"] = "pencil"
    found = [r for r in form_button_rows(page) if section.get("list_opener") and re.search(section["list_opener"], r["name"], re.IGNORECASE)]
    if not found:  # (아직 항목이 없는 섹션은 프로필에 없음)
        return []
    found[0]["element"].click()
    page.wait_for_timeout(2000)
    return form_rows(page)


def form_page_lines(page) -> list[str]:
    """Text lines of the list page: proof for lists whose entries have no edit button"""
    return [normalize(line) for line in page.locator("body").inner_text().splitlines() if line.strip()]


def form_open(page, plan: dict) -> dict:
    """Account check, what is there now, then the form with its fields"""
    page.on("filechooser", lambda chooser: None)  # (시스템 파일 창이 뜨지 않게)
    refusal = member_refusal(page, plan)
    if refusal:
        return refusal
    check_login(page)
    section, rows, kept = plan["section"], [], {}
    if section["read_back"] == "banner":
        source, file = form_keep_banner(page, plan)
        kept = {"banner_before": source, "kept_file": file}
    if section.get("list"):
        rows = form_reach_list(page, plan)
        plan["lines_before"] = form_page_lines(page)
    opened = form_reach_entry(page, plan, rows) if plan.get("entry") else form_reach_new(page, plan)
    turned_off, _ = form_quiet_notices(page, []) if opened else ([], [])
    form_stamp(page, plan)
    if opened and plan.get("file"):
        try:
            form_put_file(page, plan)
        except StepFailed as failure:  # (창은 열려 있음: 에이전트가 버튼을 골라 이어 감)
            kept["file_problem"] = str(failure)
        else:
            kept["is_picture_shown"] = form_wait_picture(page, plan)
            kept["picture_marks"] = form_picture_marks(page)
    return {"ok": True, "is_form_open": opened is not None and form_is_open(page), "opened_by": opened, "list_way": plan.get("list_way"), "entry_id": plan.get("entry_id"), "entries": [{"id": row["id"], "text": row["text"][:FORM_ROW_CHARS]} for row in rows],
            "switched_off": turned_off, **kept, **form_state(page, plan), "screenshot": form_picture(page, plan)}

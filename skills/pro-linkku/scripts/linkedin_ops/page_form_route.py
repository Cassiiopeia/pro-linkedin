"""The way to a section's form: its list, the button or address that opens it, one existing entry.
browser.py appends this file to page_engine.py"""

FORM_VIEW_PAGE_WAIT_SECONDS = 2  # 편집 주소가 아닌 화면에서 양식을 기다리는 상한
FORM_OPENER_CHANGE_WAIT_SECONDS = 3  # 여는 단추를 누른 뒤 변화 상한
FORM_ADD_SECTION_WORDS = r"^add (profile )?section|^add to profile|프로필 섹션 추가|섹션 추가|프로필 항목 추가"
FORM_OPENER_TRIES = 3
FORM_FIRST_PRESS_SECONDS = 3
FORM_EMPTY_LIST_SECONDS = 6
FORM_EMPTY_WINDOW_LOOKS = 15
FORM_EMPTY_WORDS = re.compile(r"nothing to see for now|items you add will appear here", re.IGNORECASE)
FORM_ROW_CHARS = 160
FORM_FIELD_PREFIXES = re.compile(r"^(issued by|발행처|발행 기관|발행|발급 기관|수여 기관)\s*:?\s+", re.IGNORECASE)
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
# "Edit TITLE", "Delete TITLE", "TITLE 수정": 항목 이름이 버튼 이름에 들어 있음
FORM_TITLES_SCRIPT = """() => {
  const kinds = {edit: /^(?:edit)\\s+(.+)$|^(.+?)\\s*(?:수정|편집)$/i, remove: /^(?:delete|remove)\\s+(.+)$|^(.+?)\\s*(?:삭제|제거)$/i};
  const names = [...document.querySelectorAll('main button, main a[href], main [role=button]')].filter(e => e.getClientRects().length)
    .map(e => (e.getAttribute('aria-label') || e.innerText || '').replace(/\\s+/g, ' ').trim());
  const lists = Object.values(kinds).map(words => names.map(name => words.exec(name)).filter(Boolean).map(found => found[1] || found[2]));
  return lists.sort((a, b) => b.length - a.length)[0];
}"""


def form_address(plan: dict, path: str) -> str:
    """With the member's own name: the site sends /in/me/details/... back to the profile"""
    own = plan["expected_account"].strip().lower()
    return plan["base"] + (path.replace("/in/me/", f"/in/{own}/", 1) if own and path != OWN_PROFILE_PATH else path)


def form_go(page, plan: dict, path: str) -> None:
    page.goto(form_address(plan, path), wait_until="domcontentloaded")
    check_login(page)
    check_language(page)


def form_rows(page) -> list[dict]:
    """The list is left still until its entries are there: scrolled too early it is drawn without their buttons.
    An empty list is looked at longer, because entries taken for missing ones would go in twice"""
    if "/details/" in urlsplit(page.url).path:
        form_until(page, lambda: page.evaluate(FORM_ROWS_SCRIPT) or FORM_EMPTY_WORDS.search(page.inner_text("body")), FORM_EMPTY_LIST_SECONDS)
    form_settle(page)
    page.evaluate("() => [document.scrollingElement, document.querySelector('main')].forEach(e => e && (e.scrollTop = 0))")
    page.wait_for_timeout(FORM_LOOK_MILLISECONDS)  # (맨 위로 돌아온 뒤 누름: 움직이는 중에 열린 메뉴는 바로 닫힘)
    return page.evaluate(FORM_ROWS_SCRIPT)


def form_page_lines(page) -> list[str]:
    """Text lines of the list page: proof for lists whose entries have no named buttons"""
    return [normalize(line) for line in page.locator("body").inner_text().splitlines() if line.strip()]


def form_titles(page) -> list[str]:
    """The list's entries in the order shown: by their Edit or Delete buttons, else the lines of the page"""
    return [normalize(title) for title in page.evaluate(FORM_TITLES_SCRIPT)] or form_page_lines(page)


def form_count_title(page, title: str) -> int:
    """How many entries have exactly this title; lines of the page count where no button names it"""
    return form_titles(page).count(title) or form_page_lines(page).count(title)


def form_row_fields(text: str) -> set[str]:
    """The whole fields of one row: its lines, and the parts LinkedIn joins with a dot or a comma"""
    parts = [part for line in text.split(" | ") for part in [line, *line.split(" · "), *re.split(r" · |, ", line)]]
    return {normalize(FORM_FIELD_PREFIXES.sub("", part.strip())).casefold() for part in parts}


def form_count_entry(page, section: dict, values: dict) -> int:
    """How many entries are this one: the same title, or the values of same_as in one entry (one title at two companies is two entries)"""
    wanted = [normalize(str(values[role])).casefold() for role in section.get("same_as", []) if values.get(role)]
    if len(wanted) < 2:
        return form_count_title(page, normalize(str(values[section["main_role"]])))
    return len([row for row in page.evaluate(FORM_ROWS_SCRIPT) if set(wanted) <= form_row_fields(row["text"])])


def form_count_before(plan: dict, title: str) -> int:
    """The same count for the list as it was before the form opened"""
    titles, lines = plan.get("texts_before") or ([], [])
    return titles.count(title) or lines.count(title)


def form_is_on_list(page, section: dict) -> bool:
    return bool(section.get("list")) and page_key(page.url) == page_key(section["list"])


def form_reach_list(page, plan: dict) -> list[dict]:
    """Entries of the section. Where its address only answers with the profile, the section's pencil there leads to them"""
    section, is_by_pencil = plan["section"], plan.get("list_way") == "pencil"
    is_on_profile = page_key(page.url) == page_key(OWN_PROFILE_PATH)
    if not is_by_pencil or not is_on_profile:
        form_go(page, plan, OWN_PROFILE_PATH if is_by_pencil else section["list"])
    rows = form_rows(page)
    if form_is_on_list(page, section):
        plan["list_way"] = "address"
        return rows
    plan["list_way"] = "pencil"
    found = [r for r in form_button_rows(page) if section.get("list_opener") and re.search(section["list_opener"], r["name"], re.IGNORECASE)]
    if not found and is_by_pencil:  # (지난번의 길이 없어짐: 주소부터 다시)
        plan["list_way"] = None
        return form_reach_list(page, plan)
    if not found:  # (아직 항목이 없는 섹션은 프로필에 없음)
        return []
    address, text = page.url, page.inner_text("body")
    form_press_control(found[0]["element"])
    form_until(page, lambda: page.url != address or page.inner_text("body") != text, FORM_WAIT_SECONDS)
    return form_rows(page)


def form_wait_answer(page, section: dict, before: list[str], address: str, seconds: int = FORM_WAIT_SECONDS) -> str | None:
    """What a pressed button led to: form | menu (a choice such as Add a link) | list | None"""
    found, fields = [], []

    def has_answer() -> bool:
        check_login(page)
        new = [name for name in form_buttons(page) if name not in before]
        if any(re.search(words, name, re.IGNORECASE) for words in section.get("further", []) for name in new) or form_menu(page) is not None:
            found.append("menu")
        elif form_is_open(page):
            fields.append(len(form_fields(page)))
            if len(fields) > 1 and fields[-1] == fields[-2] and (fields[-1] or len(fields) > FORM_EMPTY_WINDOW_LOOKS):  # (창이 먼저, 칸은 나중에)
                found.append("form")
        elif page.url != address and form_is_on_list(page, section):
            found.append("list")
        return bool(found)

    form_until(page, has_answer, seconds)
    return found[0] if found else None


def form_opener_rows(page, section: dict) -> list[dict]:
    """Buttons that may open the form, the surest first: its address, its names in the order of the recipe, its link"""
    rows, paths = form_button_rows(page), [path.replace("/in/me/", "/").rstrip("/") for path in section["forms"]]
    ways = [lambda r: any(path in r["href"] for path in paths)]
    ways += [lambda r, words=words: re.search(words, r["name"], re.IGNORECASE) for words in section["opener"]]
    if form_is_on_list(page, section):
        ways += [lambda r, words=words: re.search(words, r["name"], re.IGNORECASE) for words in section.get("opener_on_list", [])]
    if section.get("opener_href"):
        ways.append(lambda r: re.search(section["opener_href"], r["href"], re.IGNORECASE))
    is_profile = page_key(page.url) == page_key(OWN_PROFILE_PATH) and form_window(page) is None
    rows = [r for r in rows if not FORM_FORBIDDEN_WORDS.search(r["name"]) and not (is_profile and FORM_SENDING_WORDS.match(r["name"]))]
    rows.sort(key=lambda r: re.search(r"^view\b|보기$", r["name"], re.IGNORECASE) is not None)  # (수정 버튼이 보기보다 먼저)
    found = [row for way in ways for row in rows if way(row)]
    return list({row["index"]: row for row in found}.values())


def form_press_opener(page, section: dict) -> bool:
    """The section's own add or pencil button; True when a form or its menu came up"""
    for row in form_opener_rows(page, section)[:FORM_OPENER_TRIES]:
        before, address = form_buttons(page), page.url
        for seconds in (FORM_FIRST_PRESS_SECONDS, FORM_WAIT_SECONDS):  # (그려지는 중인 페이지는 첫 누름을 놓침)
            form_press_control(row["element"])
            answer = form_wait_answer(page, section, before, address, seconds)
            if answer or page.url != address:
                break
        if answer in ("form", "menu"):
            return True
        if answer == "list" or page.url != address:
            return answer == "list" and form_press_opener(page, section)
    return False


def form_addresses(plan: dict) -> list[str]:
    """Addresses to try, the one that worked here last time first; none when only a button worked"""
    known, paths = plan.get("known_way"), plan["section"]["forms"]
    return [] if known == "button" else sorted(paths, key=lambda path: path != known)


def form_reach_new(page, plan: dict) -> str | None:
    """Button of the open list (no page load) > direct address > button on the list or the profile. Answers how it opened"""
    section = plan["section"]
    was_on_list, addresses = form_is_on_list(page, section), form_addresses(plan)
    if was_on_list and form_press_opener(page, section):
        return "button"
    for path in addresses:
        form_go(page, plan, path)
        if form_wait_open(page, FORM_WAIT_SECONDS if "/edit/" in urlsplit(page.url).path else FORM_VIEW_PAGE_WAIT_SECONDS):
            return path
    if addresses or not was_on_list:
        if section.get("list") and plan.get("list_way") != "pencil":
            form_reach_list(page, plan)
        if form_press_opener(page, section):
            return "button"
    if page_key(page.url) != page_key(OWN_PROFILE_PATH):
        form_go(page, plan, OWN_PROFILE_PATH)
        form_settle(page)
        if form_press_opener(page, section):
            return "button"
    return "button" if form_add_section(page, section) else None


def form_add_section(page, section: dict) -> bool:
    """A section that is not on the profile yet: Add profile section > its group > its own line"""
    for words in (FORM_ADD_SECTION_WORDS, section.get("add_group")):
        found = [r for r in form_button_rows(page) if words and re.search(words, r["name"], re.IGNORECASE)]
        if found:
            before = form_buttons(page)
            form_press_control(found[0]["element"])
            form_until(page, lambda: form_buttons(page) != before, FORM_OPENER_CHANGE_WAIT_SECONDS)
        if found and form_press_opener(page, section):
            return True
    lines = [r for r in form_button_rows(page) if section.get("add_line") and re.search(section["add_line"], r["name"], re.IGNORECASE)]
    if not lines or form_window(page) is None:
        return False
    before, address = form_buttons(page), page.url
    form_press_control(lines[0]["element"])
    answer = form_wait_answer(page, section, before, address)
    if answer == "list":
        form_settle(page)
        return form_press_opener(page, section)
    return answer in ("form", "menu")


def form_reach_entry(page, plan: dict, rows: list[dict]) -> str | None:
    """The form of one existing entry, named by its id or by exactly one whole line of its row"""
    word = normalize(plan["entry"]).casefold()
    found = [row for row in rows if row["id"] == plan["entry"]] or [
        row for row in rows if word in [part.strip().casefold() for line in row["text"].split("|") for part in [line, *line.split(" · ")]]]
    if len(found) != 1:
        raise StepFailed("entry_not_unique" if found else "entry_not_found", f"{len(found)} entries match {plan['entry']!r}",
                         entries=[{"id": r["id"], "text": r["text"]} for r in found or rows],
                         next="form open the section again with --entry and the id of the meant entry")
    plan["entry_id"] = found[0]["id"]
    form_press_control(page.locator(f"[data-pl-form-row='{found[0]['id']}']").first)
    if form_wait_open(page):
        return found[0]["href"] or "button"
    if found[0]["href"]:
        form_go(page, plan, found[0]["href"])
        if form_wait_open(page):
            return found[0]["href"]
    return None


def form_open(page, plan: dict) -> dict:
    """Account check, what is there now, then the form with its fields"""
    page.on("filechooser", lambda chooser: None)  # (시스템 파일 창이 뜨지 않게)
    refusal = None if plan.get("is_account_checked") else member_refusal(page, plan)
    if refusal:
        return refusal
    check_login(page)
    section, rows, kept = plan["section"], [], {}
    if section["read_back"] == "banner":
        source, file = form_keep_banner(page, plan)
        kept = {"banner_before": source, "kept_file": file}
    if section.get("list"):
        rows = form_reach_list(page, plan)
        plan["texts_before"] = [form_titles(page), form_page_lines(page)]
    opened = form_reach_entry(page, plan, rows) if plan.get("entry") else form_reach_new(page, plan)
    if opened and plan.get("file"):
        try:
            form_put_file(page, plan)
        except StepFailed as failure:  # (창은 열려 있음: 에이전트가 버튼을 골라 이어 감)
            kept["file_problem"] = str(failure)
        else:
            kept["picture_marks"] = form_picture_marks(page)
    is_open = opened is not None and form_is_open(page)
    turned_off, _ = form_quiet_notices(page, []) if is_open else ([], [])
    form_stamp(page, plan)
    return {"ok": True, "is_form_open": is_open, "opened_by": opened, "list_way": plan.get("list_way"), "entry_id": plan.get("entry_id"), "entries": [{"id": row["id"], "text": row["text"][:FORM_ROW_CHARS]} for row in rows],
            "switched_off": turned_off, **kept, **form_state(page, plan),
            **({} if is_open and not kept.get("file_problem") else {"screenshot": screenshot(page, plan)})}

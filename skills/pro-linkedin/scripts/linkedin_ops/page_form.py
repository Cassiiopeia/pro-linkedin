"""Open, fill and save any profile form in the open window; each call is one step and the form stays open in between.
browser.py appends this file to page_engine.py. Refused here: another account, a page that changed after the yes, a second press"""

FORM_STAMP_ATTRIBUTE = "data-pl-form"
FORM_WINDOW_ATTRIBUTE = "data-pl-form-window"
FORM_WAIT_SECONDS = 8
FORM_SAVE_WAIT_SECONDS = 20
FORM_LOOK_MILLISECONDS = 150
FORM_STILL_LOOKS = 3
FORM_LOADER_SECONDS = 4  # 사라지지 않는 불러오기 표시는 여기까지만 기다림
# 글자 수, 본문이 있는지, 끝까지 내려왔는지 (내려가며 읽음), 불러오는 표시가 있는지
FORM_SETTLE_SCRIPT = """() => {
  const boxes = [document.scrollingElement, document.querySelector('main')].filter(Boolean);
  const isEnd = boxes.every(b => b.scrollTop + b.clientHeight >= b.scrollHeight - 5 || b.scrollHeight <= b.clientHeight + 5 || getComputedStyle(b).overflowY === 'visible' && b !== document.scrollingElement);
  boxes.forEach(b => b.scrollTop = b.scrollHeight);
  const isLoading = document.querySelector('[aria-busy=true], [class*=skeleton i], [class*=loader i], [role=progressbar]') !== null;
  return [document.body.innerText.length, document.body.innerText.trim().length > 0 && document.readyState !== 'loading', isEnd, isLoading];
}"""
FORM_BUTTONS_SHOWN = 40
FORM_NAME_CHARS = 80  # 버튼 이름은 여기서 잘림 (FORM_BUTTON_SCRIPT)
FORM_BUTTONS = "button, [role=button], [role=menuitem], a[href]"
FORM_COMPLAINTS = ("[role=alert], [class*=error i], [class*=invalid-feedback i], "
                   "[id*=error i]")
# 저장·보내기 버튼은 `form save` 만 누름, 삭제·유료·다른 사람에게 가는 버튼은 누르지 않음
FORM_SENDING_WORDS = re.compile(r"^(save( changes)?|apply|done|add|submit|post|publish|send|confirm|저장|변경 ?사항 저장|적용|완료|추가|제출|게시|보내기|확인)$", re.IGNORECASE)
FORM_FORBIDDEN_WORDS = re.compile(r"delete|remove|deactivate|discard|^(connect|follow|message|invite)\b|premium|slideshow|삭제|제거|탈퇴|팔로우|1촌 ?(맺기|신청)|^메시지|프리미엄|슬라이드 ?쇼", re.IGNORECASE)

FORM_BUTTON_SCRIPT = """buttons => buttons.map((e, index) => {
  const isShown = e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const name = (e.getAttribute('aria-label') || e.innerText || e.getAttribute('title') || '').replace(/\\s+/g, ' ').trim();
  const isOut = e.closest('.msg-overlay-container,[role=listbox],header nav') !== null || e.getAttribute('aria-haspopup') === 'listbox';
  const section = e.closest('section');
  const heading = section && section.querySelector('h1,h2,h3');
  return {index, name: name.slice(0, 80), href: e.getAttribute('href') || '', isShown: isShown && !isOut && !!name,
          isSubmit: e.getAttribute('type') === 'submit', section: heading ? heading.innerText.split('\\n')[0].trim().slice(0, 40) : ''};
}).filter(b => b.isShown)"""


def form_until(page, is_ready, seconds: float) -> bool:
    """Wait for a condition; the number is only the upper limit"""
    deadline = time.time() + seconds
    while True:
        if is_ready():
            return True
        if time.time() > deadline:
            return False
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS)


def form_settle(page, seconds: float = FORM_WAIT_SECONDS) -> None:
    """Until the text stands still with the page scrolled to its end (lazy parts load on the way down)"""
    last, started = [None, 0], time.time()

    def is_still() -> bool:
        check_login(page)
        now = page.evaluate(FORM_SETTLE_SCRIPT)
        last[1] = last[1] + 1 if now == last[0] and now[1] and now[2] and (not now[3] or time.time() - started > FORM_LOADER_SECONDS) else 0
        last[0] = now
        return last[1] >= FORM_STILL_LOOKS

    form_until(page, is_still, seconds)


def form_menu(page):
    """The open menu of choices, or None"""
    menus = visible(page.locator("[role=menu]:not(.msg-overlay-container *)"))
    return menus[-1] if menus else None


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
        if form_menu(page) is not None:
            return False  # (폼 대신 고르는 목록이 열림)
        count = len(form_fields(page)) if form_is_open(page) else None
        if count is not None and count == before:
            return True
        before = count
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS)
    return before is not None


def form_button_rows(page) -> list[dict]:
    """Buttons of an open menu, else of the form window, else of the page"""
    place = form_menu(page) or form_window(page)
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
    """Everything the agent judges from. Without an open form the page's own boxes (search, language) are left out"""
    is_open = form_is_open(page)
    button = form_save_button(page, plan) if is_open else None
    return {"title": form_title(page) if is_open else "", "fields": form_fields(page) if is_open else [], "buttons": form_buttons(page),
            "save_button": button["name"] if button else None, "complaints": form_complaints(page) if is_open else [],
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

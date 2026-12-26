"""A picture on its way into a form: the file picker, the editor's windows, the banner kept for undo.
browser.py appends this file to page_engine.py"""

PICTURE_DIALOG_WAIT_SECONDS = 4  # 그림 창이 그려지는 상한
FORM_FILE_PRESSES = 5  # 파일 선택 창까지 누르는 버튼 수의 상한 (카메라 > 사진 추가 > 사진 한 장 업로드)
FORM_PICTURE_WAIT_SECONDS = 40  # 큰 그림은 올라가는 데 오래 걸림
FORM_CLOSED_LOOKS = 4  # 편집 창이 닫힌 뒤 앞의 창이 다시 뜨는 사이를 닫힘으로 보지 않음
FORM_BANNER_SCRIPT = """() => {
  const wide = [...document.querySelectorAll('main img, main [style*="background-image"]')].map(e => {
    const box = e.getBoundingClientRect();
    const style = (e.style.backgroundImage || '').match(/url\\(["']?([^"')]+)/);
    return {src: e.currentSrc || e.src || (style && style[1]) || '', top: box.top + scrollY, width: box.width, height: box.height};
  }).filter(p => p.src && p.width >= 400 && p.width / Math.max(p.height, 1) >= 2.2 && p.top < 600);
  return wide.length ? wide.sort((a, b) => a.top - b.top)[0].src : null;
}"""
FORM_PICTURES_SCRIPT = """all => all.map(e => {
  const place = [getComputedStyle(e).objectPosition];
  for (let node = e; node; node = node.parentElement) {
    const moved = getComputedStyle(node).transform;
    if (moved === 'none') continue;
    const matrix = new DOMMatrixReadOnly(moved);
    const turned = [matrix.a, matrix.b, matrix.c, matrix.d, matrix.e / (node.offsetWidth || 1), matrix.f / (node.offsetHeight || 1)]
      .map(number => Math.round(number * 100) / 100).join();
    if (turned !== '1,0,0,1,0,0') place.push(turned);
  }
  return [e.src, place.join(' '), e.complete, e.naturalWidth > 64];
})"""


def form_shown_banner(page, plan: dict) -> str:
    """Key of the banner on the profile now"""
    if page_key(page.url) != page_key(OWN_PROFILE_PATH):
        form_go(page, plan, OWN_PROFILE_PATH)
    form_until(page, lambda: page.evaluate(FORM_BANNER_SCRIPT), PICTURE_DIALOG_WAIT_SECONDS)
    return form_picture_key(page.evaluate(FORM_BANNER_SCRIPT))


def form_keep_banner(page, plan: dict) -> tuple[str | None, str | None]:
    """(address of the banner shown now, file it was kept in) so that the change can be taken back"""
    if not urlsplit(page.url).path.startswith("/in/") or "/edit/" in page.url:
        form_go(page, plan, OWN_PROFILE_PATH)
    form_until(page, lambda: page.evaluate(FORM_BANNER_SCRIPT), PICTURE_DIALOG_WAIT_SECONDS)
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


def form_file_button(page, plan: dict, pressed: set) -> dict | None:
    """The next button on the way to the file picker, in the open menu or window (between two windows there is none)"""
    if form_menu(page) is None and not form_is_open(page):
        return None
    rows = [row for row in form_button_rows(page) if row["name"] not in pressed and not FORM_FORBIDDEN_WORDS.search(row["name"])]
    return next((row for words in plan["section"]["file_buttons"] for row in rows if re.search(words, row["name"], re.IGNORECASE)), None)


def form_put_file(page, plan: dict) -> None:
    """Into the window's own file field, else through the buttons that lead to the file picker; never into a field outside it.
    Done when the page shows something new with a button that keeps it"""
    choosers, pressed = [], set()
    page.on("filechooser", choosers.append)
    for _ in range(FORM_FILE_PRESSES):
        window = form_window(page)
        inputs = window.locator("input[type=file]") if window is not None else None
        if inputs is not None and inputs.count():
            before = form_look_of_window(page)
            inputs.last.set_input_files(plan["file"])
            return form_wait_picture(page, plan, before)
        wanted = []
        form_until(page, lambda: wanted.append(form_file_button(page, plan, pressed)) or wanted[-1], PICTURE_DIALOG_WAIT_SECONDS)  # (창이 아직 그려지는 중일 수 있음)
        if wanted[-1] is None:
            break
        pressed.add(wanted[-1]["name"])
        names = form_buttons(page)
        form_press_control(wanted[-1]["element"])
        form_until(page, lambda: choosers or form_buttons(page) != names, PICTURE_DIALOG_WAIT_SECONDS)
        if not choosers:
            page.wait_for_timeout(FORM_LOOK_MILLISECONDS * 2)  # (버튼은 바뀌었고 파일 창은 조금 늦는 경우)
        if choosers:
            before = form_look_of_window(page)
            choosers[0].set_files(plan["file"])
            return form_wait_picture(page, plan, before)
    raise StepFailed("no_file_field", "no button or field for the file was found; nothing was changed", **form_state(page, plan),
                     next="form press \"NAME\" --file PATH with the button in buttons that takes a picture")


def form_picture_addresses(page) -> list[str]:
    """Addresses of the previews in this window: another file picked later gets another address"""
    return scope_of(page).locator("img[src^='blob:'], img[src^='data:']").evaluate_all("all => all.map(e => e.src.slice(0, 200))")


def form_picture_look(page, had_preview: bool) -> list[str] | None:
    """Address and placement of each picture now; None while one of them is still loading"""
    rows = scope_of(page).locator("img").evaluate_all(FORM_PICTURES_SCRIPT)
    previews = [row for row in rows if row[0].startswith(("blob:", "data:"))]
    chosen = previews or (rows if had_preview else [])
    if not all(is_loaded for _, _, is_loaded, _ in chosen):
        return None
    return [f"{hashlib.sha256(source.encode()).hexdigest()[:16] if source.startswith(('blob:', 'data:')) else form_picture_key(source)} {place}"
            for source, place, _, is_large in chosen if is_large]


def form_picture_marks(page, had_preview: bool = False) -> list[str]:
    """What tells the shown picture from another one or another crop, taken when two looks in a row are equal:
    a dialog still opening or a preview still loading is not taken half way.
    Uploaded addresses count only after a preview of the file was seen, so a window that never showed the file has no marks"""
    deadline, last = time.time() + PICTURE_DIALOG_WAIT_SECONDS, None
    while True:
        look = form_picture_look(page, had_preview)
        if (look and look == last) or time.time() > deadline:
            return look or []
        last = look
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS * 2)


def form_look_of_window(page) -> tuple:
    return form_title(page), form_buttons(page), form_picture_addresses(page)


def form_wait_picture(page, plan: dict, before: tuple) -> None:
    """Something new since the file went in (the editor, or the picture in the same window) and a button that keeps it"""
    looks = [before]

    def is_shown() -> bool:
        looks.append(form_look_of_window(page))
        button = form_save_button(page, plan) if looks[-1] != before and looks[-1] == looks[-2] else None
        return bool(button) and button["element"].is_enabled() and bool(visible(scope_of(page).locator(PREVIEW_SELECTOR + ", img")))

    if not form_until(page, is_shown, FORM_PICTURE_WAIT_SECONDS):
        raise StepFailed("picture_not_shown", "the page does not show the picture; nothing was saved", **form_state(page, plan))


def section_is_picture(plan: dict) -> bool:
    return plan["section"]["read_back"] == "banner"


def form_finish_picture(page, plan: dict, pressed: set, complaints_before: list[str]) -> tuple[str, list[str]]:
    """Apply, then Save: the same picture and the same yes, so a save button that comes up next is pressed too (each name once)"""
    started, closed_looks = time.time(), 0
    while time.time() - started < FORM_PICTURE_WAIT_SECONDS:
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS * 2)
        check_login(page)
        closed_looks = closed_looks + 1 if form_window(page) is None else 0
        if closed_looks > FORM_CLOSED_LOOKS:
            return "closed", []
        if closed_looks:
            continue
        new = [text for text in form_complaints(page) if text not in complaints_before]
        if new and time.time() - started > 2:
            return "complained", new
        rows = [row for row in form_button_rows(page) if row["name"] not in pressed and row["element"].is_enabled()]
        following = next((row for word in plan["save_words"] for row in rows if names_pattern(word).match(row["name"])), None)
        if following:
            pressed.add(following["name"])
            form_press_control(following["element"])
    return "still_open", []

"""Proof that a press did something. browser.py appends this file to page_engine.py, so both run as one script"""

PROOF_POLL_MILLISECONDS = 500  # 누름 증거를 다시 보는 간격
ACTIVITY_SETTLE_MILLISECONDS = 2500  # 활동 목록이 올라오는 시간
PROOF_PAGE_SETTLE_MILLISECONDS = 3000  # 결과를 확인하러 연 화면의 대기
MANUAL_PRESS_SETTLE_MILLISECONDS = 3000  # 사람이 누르는 종류의 누름 뒤 대기
CONFIRM_POLL_MILLISECONDS = 1500  # 성공 확인을 다시 보는 간격


# Places where the sent text shows up outside any input box: innermost matching containers, or the whole body
EVIDENCE_SCRIPT = """([selectors, wanted]) => {
  const strip = s => (s || '').replace(/\\s+/g, '');
  const own = el => {
    const copy = el.cloneNode(true);
    copy.querySelectorAll('[contenteditable=true],textarea,input,[role=textbox],script,style,dialog,[role=dialog]')
      .forEach(n => n.remove());
    return strip(copy.textContent);
  };
  const key = strip(wanted);
  if (!selectors) return own(document.body).split(key).length - 1;
  return [...document.querySelectorAll(selectors)].filter(el => own(el).includes(key)
    && ![...el.querySelectorAll(selectors)].some(n => own(n).includes(key))).length;
}"""


def evidence_count(page, plan: dict) -> int:
    success = plan["success"]
    wanted = normalize(plan["values"][success["param"]])[:EVIDENCE_CHARS]
    selectors = ", ".join(success.get("selectors", [])) or None
    return page.evaluate(EVIDENCE_SCRIPT, [selectors, wanted])


def listed_count(page, plan: dict, is_list_needed: bool = False) -> int | None:
    """Lines equal to the entry's name on the list page, read in a separate tab so the form stays as it is"""
    other = page.context.new_page()
    try:
        other.goto(plan["base"] + plan["success"]["url"], wait_until="domcontentloaded")
        other.wait_for_timeout(PAGE_CONTENT_SETTLE_MILLISECONDS)
        check_login(other)
        wanted = normalize(plan["values"][plan["success"]["param"]])
        # 삭제 확인: 아직 안 그려진 목록을 "없어졌다" 로 읽지 않음
        is_unread = is_list_needed and not other.locator("a[href*='/edit/forms/']:not([href*='/forms/new'])").count() \
            and not FORM_EMPTY_WORDS.search(other.inner_text("body"))
        count = [line.strip() for line in other.inner_text("body").splitlines()].count(wanted)
        if is_list_needed:
            # 지웠다고 말하지 못할 때 까닭을 알림: 이름이 아직 보임 / 항목이 하나도 안 보임
            plan["list_state"] = "still_shown" if count else "nothing_seen" if is_unread else None
        return None if is_unread else count
    finally:
        other.close()


def form_shows_values(page, plan: dict) -> bool:
    """Open the edit form again in a separate tab and compare every changed box"""
    steps = [s for s in plan["steps"] if s["do"] in ("fill", "select") and s.get("param") in kept_fields(plan)]
    if not steps:
        return False
    other = page.context.new_page()
    try:
        other.goto(plan["base"] + plan["url"], wait_until="domcontentloaded")
        check_login(other)
        for step in steps:
            element, _ = find_one(other, with_known(step, plan["values"]))
            if normalize(read_value(element)) != normalize(plan["values"][step["param"]]):
                return False
        return True
    finally:
        other.close()


# 글 목록의 작성자 사진(48px)보다 큰 그림만 첨부로 판단
PICTURE_MIN_WIDTH_PIXELS = 100


def picture_state(page, plan: dict) -> str:
    """Read the new entry back: "seen" or "not_seen" (not proof that it is missing)"""
    is_post = plan["success"]["kind"] == "new_text"
    other = page.context.new_page()
    try:
        other.goto(plan["base"] + (ACTIVITY_PATH if is_post else plan["success"]["url"]), wait_until="domcontentloaded")
        other.wait_for_timeout(PAGE_CONTENT_SETTLE_MILLISECONDS)
        check_login(other)
        value = plan["values"][plan["editor_param"] if is_post else plan["success"]["param"]]
        wanted = value.strip().splitlines()[0]
        rows = other.locator("li, article, [role=listitem]").filter(has_text=wanted)
        widths = rows.first.locator("img").evaluate_all("(all) => all.map(i => i.getBoundingClientRect().width)") \
            if rows.count() else []
        count = sum(width >= PICTURE_MIN_WIDTH_PIXELS for width in widths) + (hidden_count(rows.first) if widths else 0)
        if plan.get("video") and rows.count():
            count = rows.first.locator("video").count()
        link = rows.first.locator("a[href*='urn:li:activity:']") if is_post and rows.count() else None
        found = re.search(r"urn:li:activity:(\d+)", link.first.get_attribute("href")) if link and link.count() else None
        if found:
            plan["post_url"] = post_page_url(plan, found.group(1))
        return "seen" if count >= len(plan.get("images") or [1]) else "not_seen"
    finally:
        other.close()


# 새 글이 내 글 목록에 뜨기까지 기다리는 횟수와 간격 (실제 사이트 약 90초)
POST_LIST_ATTEMPTS = 7
POST_LIST_WAIT_MILLISECONDS = 20_000


LINK_CARD_SECONDS = 10
LINK_CARD_TEXT_CHARS = 300
# LinkedIn 은 http 없는 주소(example.org)에도 카드를 붙임
BARE_DOMAIN = re.compile(r"(?<![@\w.-])(?:[a-z0-9-]+\.)+[a-z]{2,}(?![\w-])", re.IGNORECASE)


def link_card_state(page, plan: dict, wanted: str | None = None) -> str | None:
    """A post with a link and no media: "attached" only when a known card area is seen in the composer, "not_seen"
    after waiting, "not_checked" while recipes.json names no card area. None when no link card is expected"""
    text = plan["values"].get(plan.get("editor_param") or "", "")
    if plan.get("link_card") is None or plan.get("image") or plan.get("images") or plan.get("video") or not (LINK_IN_TEXT.search(text) or BARE_DOMAIN.search(text)):
        return None
    selectors = plan["link_card"].get("selectors") or []
    if not selectors:
        return "not_checked"
    seconds = 0 if wanted == "not_seen" else LINK_CARD_SECONDS
    started = time.time()
    while True:
        dialog = top_dialog(page)
        if dialog is not None and any(card.is_visible() for card in dialog.query_selector_all(", ".join(selectors))):
            return "attached"
        if time.time() - started >= seconds:
            return "not_seen"
        page.wait_for_timeout(PROOF_POLL_MILLISECONDS)


def link_card_text(page, plan: dict) -> str:
    """The words on the card in the composer (title, site), as the linked page gave them to LinkedIn"""
    dialog = top_dialog(page)
    selectors = (plan["link_card"] or {}).get("selectors") or []
    cards = [c for c in dialog.query_selector_all(", ".join(selectors)) if c.is_visible()] if dialog and selectors else []
    return normalize(cards[0].inner_text())[:LINK_CARD_TEXT_CHARS] if cards else ""


def is_new_post(plan: dict) -> bool:
    return plan["success"]["kind"] == "new_text" and plan["url"] == "/feed/"


def own_post_rows(page, plan: dict) -> list[dict]:
    """내 글 목록을 새 탭에서 읽기 (작성 창은 그대로)"""
    other = page.context.new_page()
    try:
        other.goto(plan["base"] + ACTIVITY_PATH, wait_until="domcontentloaded")
        check_login(other)
        other.wait_for_timeout(ACTIVITY_SETTLE_MILLISECONDS)
        return other.locator("[role=listitem]").evaluate_all(POSTS_SCRIPT)
    finally:
        other.close()


ANSWER_MAX_BYTES = 400_000
VIDEO_PROCESSING_SECONDS = 120
SLOWEST_UPLOAD_BYTES_PER_SECOND = 250_000
MAX_ANSWERED_IDS = 3


def watch_new_ids(page, known_ids: set[str]) -> list[str]:
    """게시를 누른 뒤 페이지가 받은 응답 속 새 글 번호 (요청은 페이지가 보냄, 여기서는 듣기만)"""
    found: list[str] = []

    def on_finished(request) -> None:
        if request.method != "POST" or request.resource_type not in ("xhr", "fetch"):
            return
        try:
            body = request.response().body()
        except Exception:  # 이동으로 사라진 응답
            return
        if len(body) <= ANSWER_MAX_BYTES:
            for number in re.findall(rb"urn(?::|%3A)li(?::|%3A)activity(?::|%3A)(\d{15,})", body):
                if number.decode() not in known_ids and number.decode() not in found:
                    found.append(number.decode())

    page.on("requestfinished", on_finished)
    return found


def answered_post_url(page, plan: dict) -> str | None:
    """응답에서 들은 번호 중 본문이 승인한 글과 같은 글의 주소"""
    for number in plan.get("answered_ids", [])[:MAX_ANSWERED_IDS]:
        url = post_page_url(plan, number)
        try:
            seen = read_post(page, url)
        except Exception:  # 번호 하나가 안 열려도 글 목록에서 찾기는 계속
            continue
        if bare_words(plan["values"][plan["editor_param"]])[:200] in bare_words(seen["text"]):
            plan["post_page_read"] = seen
            return url
    return None


def new_post_url(page, plan: dict, known_ids: set[str]) -> str | None:
    """누르기 전에 없던 id 중 첫 줄이 같은 글의 주소. 옛 글은 고르지 않음 (#306)"""
    wanted = " ".join(plan["values"][plan["editor_param"]].strip().splitlines()[0].split())[:80]
    answered = answered_post_url(page, plan)
    if answered:
        return answered
    for attempt in range(POST_LIST_ATTEMPTS):
        if attempt:
            page.wait_for_timeout(POST_LIST_WAIT_MILLISECONDS)
        found = [row for row in own_post_rows(page, plan) if row["activity"] not in known_ids and row["text"].startswith(wanted)]
        if found:
            return post_page_url(plan, found[0]["activity"])
    return None


def read_post(page, url: str) -> dict:
    """The published post on its own page: whole text, number of pictures, sizes of the tiles shown"""
    other = page.context.new_page()
    try:
        other.goto(url, wait_until="domcontentloaded")
        other.wait_for_timeout(PROOF_PAGE_SETTLE_MILLISECONDS)
        check_login(other)
        body = other.locator("main").first
        sizes = body.locator("img[src*='feedshare']").evaluate_all("(all) => all.map(i => [i.naturalWidth, i.naturalHeight])")
        return {"text": body.inner_text(), "videos": body.locator("video").count(), "pictures": len(sizes) + (hidden_count(body) if sizes else 0), "sizes": sizes}
    finally:
        other.close()


def confirmation_seconds(plan: dict) -> float:
    """동영상은 게시를 누른 뒤에 올라감: 전송(PUT) > 처리 확인 반복 > 글 생성 (#324)"""
    if not plan.get("video"):
        return SUCCESS_WAIT_SECONDS
    return VIDEO_PROCESSING_SECONDS + plan["video"]["bytes"] / SLOWEST_UPLOAD_BYTES_PER_SECOND


def wait_for_confirmation(page, plan: dict, before: int) -> bool:
    """Only new, visible proof counts. Anything unclear is reported as unconfirmed"""
    kind = plan["success"]["kind"]
    if kind == "manual":
        page.wait_for_timeout(MANUAL_PRESS_SETTLE_MILLISECONDS)
        return False
    started, wait_seconds = time.time(), confirmation_seconds(plan)
    while time.time() - started < wait_seconds:
        page.wait_for_timeout(CONFIRM_POLL_MILLISECONDS)
        check_login(page)
        is_form_open = bool(visible(page.locator(DIALOG_SELECTOR)))
        if kind == "gone_post":
            if not is_form_open and post_is_gone(page, plan):
                return True
        elif kind == "edited_post":
            if not is_form_open and post_shows_text(page, plan):
                return True
        elif kind == "gone_comment":
            if not is_form_open and not matching_comments(page, plan):
                return True
        elif kind == "new_text":
            editors = page.locator(f"[{FIELD_ATTRIBUTE}='{plan['editor_param']}']")
            is_box_clear = not (editors.count() and editors.first.is_visible() and normalize(read_value(editors.first)))
            if is_box_clear and evidence_count(page, plan) > before:
                return True
        elif not is_form_open or time.time() - started > 8:
            if kind == "listed" and listed_count(page, plan) > before:
                return True
            if kind == "unlisted":
                now = listed_count(page, plan, is_list_needed=True)
                if now is not None and now < before:
                    return True
            if kind == "form_shows" and not is_form_open and form_shows_values(page, plan):
                return True
    return False

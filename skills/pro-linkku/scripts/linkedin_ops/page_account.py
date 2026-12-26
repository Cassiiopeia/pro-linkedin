"""Read-only pages about one's own account: posts, post numbers, profile viewers, notifications, and a label check.
browser.py appends this file to page_engine.py"""

# Each card is the largest box around a time mark ("2h") that holds no other time mark
NOTIFICATIONS_SCRIPT = """() => {
  const main = document.querySelector('main') || document.body;
  const times = [...main.querySelectorAll('*')].filter(e => !e.children.length
    && /^\\d+\\s?(s|m|h|d|w|mo|yr|초|분|시간|일|주|개월|년)$/.test(e.textContent.trim()));
  return times.map(time => {
    let card = time;
    while (card.parentElement && card.parentElement !== main && times.filter(t => card.parentElement.contains(t)).length === 1)
      card = card.parentElement;
    const age = time.textContent.trim();
    const lines = card.innerText.split('\\n').map(s => s.trim()).filter(s => s && s !== age);
    const link = [...card.querySelectorAll('a[href]')].map(a => new URL(a.href, location.href).pathname)
      .find(path => !path.startsWith('/in/'));
    return {text: lines.join(' | ').slice(0, 300), age, link: link || null};
  }).filter(row => row.text);
}"""
PEOPLE_SCRIPT = """links => [...new Map(links.map(a => [a.pathname, a.innerText.split('\\n').map(s => s.trim())
  .filter(Boolean)])).entries()].filter(([, lines]) => lines.length > 1).map(([profile, lines]) => ({profile, lines}))"""
POSTS_SCRIPT = """items => items.map(e => {
  const link = e.querySelector("a[href*='urn:li:activity:']");
  const id = link && (link.getAttribute('href').match(/urn:li:activity:(\\d+)/) || [])[1];
  const text = (e.querySelector('[data-testid="expandable-text-box"]') || {}).innerText || '';
  return id && {activity: id, text: text.replace(/\\s+/g, ' ').trim().slice(0, 200)};
}).filter(Boolean)"""
# The live site scrolls <main>, not the window: a mouse wheel at the corner moves nothing
SCROLL_DOWN_SCRIPT = """() => {
  const main = document.querySelector('main');
  const box = main && main.scrollHeight > main.clientHeight && /(auto|scroll)/.test(getComputedStyle(main).overflowY)
    ? main : document.scrollingElement;
  box.scrollTop += box.clientHeight;
  return box.scrollTop + box.clientHeight >= box.scrollHeight - 2;
}"""


def open_read(page, plan: dict, ready: str, settle: int = PAGE_CONTENT_SETTLE_MILLISECONDS) -> None:
    """Go to the page and give its content time to arrive; a paywall redirect is its own answer"""
    page.goto(plan["base"] + plan["url"], wait_until="domcontentloaded")
    check_login(page)
    if urlsplit(page.url).path.startswith("/premium"):
        raise StepFailed("needs_premium", "LinkedIn shows this page to Premium members only")
    try:
        page.wait_for_selector(ready, timeout=STEP_WAIT_SECONDS * 1000, state="attached")
    except Exception:  # an empty list is a valid page; the caller decides from the content
        pass
    page.wait_for_timeout(settle)


def page_lines(page) -> list[str]:
    main = page.locator("main")
    text = main.first.inner_text() if main.count() else page.inner_text("body")
    return [line.strip() for line in text.splitlines() if line.strip()]


def as_number(text: str) -> int | None:
    digits = text.replace(",", "")
    return int(digits) if digits.isdigit() else None


POSTS_STABLE_ROUNDS = 3


def scroll_down(page) -> bool:
    """One screen further; True at the bottom"""
    is_at_bottom = page.evaluate(SCROLL_DOWN_SCRIPT)
    page.wait_for_timeout(SCROLL_PAUSE_MILLISECONDS)
    return is_at_bottom


def scroll_to_end(page) -> None:
    """Lazy parts load on the way down"""
    for _ in range(POSTS_SCROLL_ROUNDS):
        if scroll_down(page):
            return


def press_show_more(page) -> bool:
    for name in MORE_BUTTONS:
        found = visible(page.locator("main").get_by_role("button", name=names_pattern(name)))
        if len(found) == 1:
            found[0].click()
            return True
    return False


def read_posts(page, plan: dict) -> dict:
    """Own posts, scrolled until the list stops growing; is_complete says the end was reached before the cap"""
    open_read(page, plan, "[role=listitem] a[href*='urn:li:activity:']")
    rows, stable = [], 0
    for _ in range(POSTS_SCROLL_ROUNDS):
        latest = page.locator("[role=listitem]").evaluate_all(POSTS_SCRIPT)
        stable = stable + 1 if len(latest) == len(rows) else 0
        rows = latest
        if stable >= POSTS_STABLE_ROUNDS or len(rows) >= plan.get("limit", 20) and not plan.get("want_all"):
            break
        if scroll_down(page) and press_show_more(page):
            stable = 0
    for row in rows:
        row["url"] = post_page_url(plan, row["activity"])
    is_complete = stable >= POSTS_STABLE_ROUNDS
    return {"ok": True, "posts": rows[:plan.get("limit", 20)], "is_complete": is_complete}


STATS_POLL_MILLISECONDS = 1000
STATS_STABLE_POLLS = 3  # page text unchanged for this many polls in a row


def parse_stats(lines: list[str], plan: dict) -> dict:
    """Some numbers stand before their label and some after it; both lists are data in recipes.json"""
    stats = {}
    for key, labels, offset in ([(k, v, -1) for k, v in plan["value_then_label"].items()]
                                + [(k, v, 1) for k, v in plan["label_then_value"].items()]):
        for index, line in enumerate(lines):
            position = index + offset
            if line not in labels or not 0 <= position < len(lines):
                continue
            value = lines[position]
            number = as_number(value)
            if number is not None or re.fullmatch(r"\d+(\.\d+)?%", value):
                stats[key] = value if number is None else number
                break
    return stats


def wait_for_stable_stats(page, plan: dict) -> list[str]:
    """Poll until the text stops changing and the Discovery numbers are there, or the time limit passes"""
    deadline = time.time() + plan["stable_wait_seconds"]
    lines, unchanged = page_lines(page), 0
    while time.time() < deadline:
        page.wait_for_timeout(STATS_POLL_MILLISECONDS)
        latest = page_lines(page)
        unchanged = unchanged + 1 if latest == lines else 0
        lines = latest
        if unchanged >= STATS_STABLE_POLLS and all(key in parse_stats(lines, plan) for key in plan["required"]):
            break
    return lines


def read_post_stats(page, plan: dict) -> dict:
    """Numbers of one post: wait for the late Discovery block, then parse; missing required numbers are an error"""
    open_read(page, plan, "main")
    stats = parse_stats(wait_for_stable_stats(page, plan), plan)
    if not stats:
        raise StepFailed("selector_drift", "no known number on the analytics page", step="post-stats")
    missing = [key for key in plan["required"] if key not in stats]
    if missing:
        raise StepFailed("stats_incomplete", f"still missing after waiting: {', '.join(missing)}", step="post-stats",
                         missing=missing, stats=stats)
    return {"ok": True, "stats": stats}


def read_viewers(page, plan: dict) -> dict:
    open_read(page, plan, "main")
    lines = page_lines(page)
    total = next((as_number(lines[i - 1]) for i, line in enumerate(lines)
                  if i and re.search(VIEWER_TOTAL_PATTERN, line, re.IGNORECASE)), None)
    window = next((line for line in lines if re.match(VIEWER_WINDOW_PATTERN, line, re.IGNORECASE)), None)
    anonymous = [line for line in lines if re.match(r"someone (at|in|from)\b", line, re.IGNORECASE)]
    viewers = page.locator("main a[href*='/in/']").evaluate_all(PEOPLE_SCRIPT)
    if total is None and not anonymous and not viewers:
        raise StepFailed("selector_drift", "no viewer information found on the page", step="viewers")
    is_limited = any(mark in line.lower() for line in lines for mark in PREMIUM_MARKS)
    return {"ok": True, "total": total, "window": window, "viewers": viewers, "anonymous": anonymous,
            "premium_limited": is_limited}


def read_notifications(page, plan: dict) -> dict:
    open_read(page, plan, "main a[href]")
    return {"ok": True, "notifications": page.evaluate(NOTIFICATIONS_SCRIPT)[:plan.get("limit", 20)]}


def probe(page, plan: dict) -> dict:
    """Open each page and look for its first control without pressing anything"""
    rows = []
    for check in plan["checks"]:
        page.goto(form_address(plan, check["url"]), wait_until="domcontentloaded")
        check_login(page)
        if check.get("is_form"):  # 양식: 주소가 열리고 칸이 보이는지만 (아무것도 누르지 않음)
            is_open = form_wait_open(page)
            rows.append({"action": check["action"], "ok": is_open,
                         **({} if is_open else {"code": "form_not_open_yet", "candidates": [b["name"] for b in form_buttons(page)][:20]
                                                if form_window(page) is not None else []})})
            continue
        try:
            find_one(page, check["step"], wait=plan.get("wait", STEP_WAIT_SECONDS))
            rows.append({"action": check["action"], "ok": True})
        except StepFailed as failure:
            rows.append({"action": check["action"], "ok": False, "code": failure.code, "step": check["step"]["id"],
                         "expected": check["step"]["names"], "candidates": failure.details.get("candidates", [])[:20]})
    return {"ok": True, "checks": rows}


def read_photo_current(page, plan: dict) -> dict:
    """Current profile photo > file (undo copy); no photo image on the page answers has_photo false and saves nothing"""
    check_login(page)
    page.wait_for_timeout(PAGE_CONTENT_SETTLE_MILLISECONDS)
    image = page.locator(PHOTO_IMAGE_SELECTOR)
    if not image.count():
        return {"ok": True, "has_photo": False}
    source = image.first.get_attribute("src")
    if not source:  # 로그아웃 화면(authwall)의 자리 표시 이미지는 src 없음 > 빈 결과로 두어 로그인 판정 (#273)
        return {"ok": True, "has_photo": False}
    answer = page.request.get(urljoin(page.url, source))
    if not answer.ok:
        return {"ok": False, "code": "photo_unreadable", "error": f"the photo address answered {answer.status}"}
    if not answer.headers.get("content-type", "").startswith("image/"):  # 웹 페이지를 되돌리기 사본으로 저장하지 않음
        return {"ok": False, "code": "photo_unreadable", "error": "the photo address did not answer with a picture"}
    content = answer.body()
    Path(plan["save_to"]).parent.mkdir(parents=True, exist_ok=True)
    Path(plan["save_to"]).write_bytes(content)
    return {"ok": True, "has_photo": True, "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}


# 프로필 한 화면의 원문: 읽기만 함 (누르기·입력 없음)
PROFILE_DUMP_SCRIPT = """() => {
  const entry = "li, [role=listitem], [componentkey*='entity-collection-item']";
  const root = document.querySelector('main') || document.body;
  // 사이트 바닥글도 main 안의 목록이라, 그 링크는 항목이 아님. 목록 위의 거르기 탭(nav, tablist)도 화면 언어와 상관없이 항목이 아님
  const isEntry = i => !i.parentElement.closest(entry) && !i.closest('footer, [role=contentinfo], nav, [role=tablist], [role=tab]');
  // 카드 줄(carousel)은 따로 감싼 section 이어도 제목 있는 바깥 section 의 것
  const whole = 'section:not([data-testid=carousel])';
  const own = section => {
    let text = section.innerText;
    for (const inner of section.querySelectorAll(whole)) if (inner.innerText) text = text.split(inner.innerText).join('');
    return text.trim();
  };
  return {
    text: root.innerText, html: root.outerHTML,
    sections: [...root.querySelectorAll(whole)].map(s => ({name: ((s.querySelector('h1,h2,h3') || {}).innerText || '').split('\\n')[0].trim(), text: own(s),
      items: [...s.querySelectorAll(entry)].filter(i => i.closest(whole) === s && isEntry(i))
        .map(i => i.innerText.trim()).filter(Boolean)})),
    items: [...root.querySelectorAll(entry)].filter(isEntry)
      .map(i => i.innerText.trim()).filter(Boolean),
    images: [...root.querySelectorAll('img')].map(i => ({src: i.currentSrc || i.src, alt: i.alt, width: i.naturalWidth, height: i.naturalHeight}))
  };
}"""


PROFILE_SETTLE_MILLISECONDS = 500
PROFILE_PAUSE_MILLISECONDS = 350  # 바닥에서 글이 3번 연속 그대로면 다 뜬 것
CAROUSEL = "section[data-testid=carousel]"
CAROUSEL_ROUNDS = 30
CARD_WAIT_SECONDS = 8


def walk_carousels(page) -> dict:
    """Heading of each section with a row of cards > {cards, is_complete}; the row loads late and only in part.
    Only the row is scrolled and its Next arrow used; nothing is opened or saved"""
    found = {}
    for carousel in page.locator(f"main {CAROUSEL}").all():
        holder = carousel.locator("xpath=ancestor::section[.//h2][1]")
        if not holder.count():
            continue
        name = (holder.locator("h2").first.inner_text() or "").split("\n")[0].strip()
        if name.lower() not in FEATURED_HEADINGS:  # 맨 위 카드의 안내 줄은 걷지 않음
            continue
        carousel.scroll_into_view_if_needed()
        try:
            carousel.locator("li").first.wait_for(timeout=CARD_WAIT_SECONDS * 1000)
        except Exception:  # 카드가 끝내 없으면 읽지 못한 것
            pass
        cards, stable = [], 0
        for _ in range(CAROUSEL_ROUNDS):
            shown = [text.strip() for text in carousel.locator("li").all_inner_texts()]
            fresh = [text for text in shown if text and text not in cards]
            cards += fresh
            stable = 0 if fresh else stable + 1
            if stable >= POSTS_STABLE_ROUNDS:
                break
            following = [button for button in visible(holder.locator(NEXT_CARD_BUTTONS)) if button.is_enabled()]
            if following:
                following[0].click()
            if carousel.locator("li").count():
                carousel.locator("li").last.evaluate("e => e.scrollIntoView({inline: 'end', block: 'nearest'})")
            page.wait_for_timeout(PROFILE_PAUSE_MILLISECONDS)
        found[name] = {"cards": cards, "is_complete": bool(cards) and stable >= POSTS_STABLE_ROUNDS}
    return found


# 전체 프로필 사진에는 본인 칸만: 목록에 없는 칸(새로 생겼거나 모르는 칸)은 빼고 이름만 알림
OWN_SECTIONS_SCRIPT = """([names, keepFirst]) => {
  const main = document.querySelector('main');
  if (!main) return {kept: 0, left_out: []};
  const titleOf = s => ((s.querySelector('h1,h2,h3') || {}).innerText || '').split('\\n')[0].trim();
  const sections = [...main.querySelectorAll('section:not([data-testid=carousel])')];
  const first = keepFirst ? sections.find(s => s.getClientRects().length) : null;
  const kept = sections.filter(s => s === first || names.includes(titleOf(s).toLowerCase()));
  const out = sections.filter(s => !kept.includes(s) && !kept.some(k => s.contains(k)) && (titleOf(s) || !kept.some(k => k.contains(s))));
  const leftOut = [...new Set(out.map(titleOf).filter(Boolean).map(t => t.slice(0, 60)))];
  kept.forEach(s => s.setAttribute('data-pl-own', '1'));
  out.forEach(s => s.setAttribute('data-pl-out', '1'));
  const style = document.createElement('style');
  style.setAttribute('data-pl-hide', '1');
  style.textContent = 'main { visibility: hidden !important } main [data-pl-own] { visibility: visible !important } main [data-pl-out] { display: none !important }';
  document.head.appendChild(style);
  return {kept: kept.length, left_out: leftOut};
}"""


def read_profile_page(page, plan: dict) -> dict:
    """One profile or detail page, scrolled until it stops growing; photo and banner files come along when present"""
    open_read(page, plan, "main section, main li, main", PROFILE_SETTLE_MILLISECONDS)
    previous, stable = -1, 0
    for _ in range(POSTS_SCROLL_ROUNDS):
        is_at_bottom = page.evaluate(SCROLL_DOWN_SCRIPT)
        page.wait_for_timeout(PROFILE_PAUSE_MILLISECONDS)
        length = page.evaluate("() => (document.querySelector('main') || document.body).innerText.length")
        stable = stable + 1 if is_at_bottom and length == previous else 0
        previous = length
        if stable >= POSTS_STABLE_ROUNDS:
            break
    check_protection(page)
    rows = walk_carousels(page)
    dump = page.evaluate(PROFILE_DUMP_SCRIPT)
    for section in dump["sections"]:
        if section["name"] in rows:
            section["items"], section["is_walked"] = rows[section["name"]]["cards"], rows[section["name"]]["is_complete"]
    files = {}
    for name, marker in (("photo", "profile-displayphoto"), ("banner", "displaybackgroundimage")) if plan.get("want_images") else ():
        found = sorted((i for i in dump["images"] if marker in i["src"]), key=lambda i: i["width"] * i["height"])
        if found:  # an image request with the window's own session, not a page load
            reply = page.context.request.get(found[-1]["src"])
            if reply.ok:
                files[name] = base64.b64encode(reply.body()).decode("ascii")
    left_out = []
    if plan.get("screenshot"):
        page.evaluate("() => { const main = document.querySelector('main'); if (main) main.scrollTop = 0; window.scrollTo(0, 0); }")
        page.evaluate(HIDE_OTHERS_SCRIPT)
        try:
            own = page.evaluate(OWN_SECTIONS_SCRIPT, [plan["own_sections"], plan["has_top_card"]])
            left_out = own["left_out"]
            if own["kept"]:  # 본인 칸을 하나도 못 찾으면 사진 없음
                box = page.locator("main").first.bounding_box()  # main 은 가려 둔 상태라 요소 캡처는 기다리다 멈춤
                page.screenshot(path=plan["screenshot"], clip=box, full_page=True)
        finally:
            page.evaluate(SHOW_OTHERS_SCRIPT)
    return {"ok": True, "url_path": urlsplit(page.url).path, "dump": dump, "files": files, "left_out": left_out, "is_complete": stable >= POSTS_STABLE_ROUNDS}


def read_contact_links(page, plan: dict) -> dict:
    """Contact info dialog > web link addresses only; mail, phone, birthday and address never leave the page"""
    open_read(page, plan, "[role=dialog] a, dialog a")
    check_protection(page)
    links = page.evaluate(CONTACT_LINKS_SCRIPT)
    return {"ok": links is not None, "code": "ok" if links is not None else "no_contact_dialog", "links": links or []}


# 연락처 창의 웹 링크만 (LinkedIn, 지도, 메일, 전화 제외); 창이 없으면 null
CONTACT_LINKS_SCRIPT = """() => {
  const dialog = document.querySelector('[role=dialog], dialog[open]');
  if (!dialog) return null;
  return [...dialog.querySelectorAll('a[href]')].map(a => a.href)
    .filter(h => /^https?:/.test(h) && !/linkedin\\.com|\\/maps|maps\\./.test(new URL(h).host + new URL(h).pathname));
}"""


ACCOUNT_READS = {"contact-links": read_contact_links, "profile-page": read_profile_page, "photo-current": read_photo_current, "posts": read_posts, "post-stats": read_post_stats, "viewers": read_viewers,
                 "notifications": read_notifications}

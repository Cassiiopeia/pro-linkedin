"""Read any LinkedIn page as text and links; nothing is typed or saved. browser.py appends this file to page_engine.py"""

VIEW_PAGE_SETTLE_MILLISECONDS = 2500  # 읽을 화면을 연 뒤
VIEW_LINKS_SCRIPT = """links => [...new Map(links.map(a => [a.pathname + a.search,
  {text: a.innerText.replace(/\\s+/g, ' ').trim().slice(0, 80), path: a.pathname}])).values()].filter(row => row.text)"""
# 화면 상단 메뉴의 안 읽은 수 (아무것도 열지 않고 확인)
BADGES_SCRIPT = """() => [...document.querySelectorAll('header a[href], nav a[href]')]
  .map(a => ({path: new URL(a.href, location.href).pathname,
              label: (a.getAttribute('aria-label') || a.innerText).replace(/\\s+/g, ' ').trim()}))
  .filter(row => row.label)"""
# 목록을 더 불러오는 버튼만 (다른 동작 버튼은 누르지 않음)
VIEW_MORE_BUTTONS = ["Show more results", "결과 더보기"]
VIEW_LINK_LIMIT = 60
VIEW_UNAVAILABLE_PATHS = ("/404", "/in/unavailable", "/company/unavailable")


def view_page(page, plan: dict) -> dict:
    """Read in a new tab, so a filled form or draft in the user's window stays as it is"""
    tab = page.context.new_page()
    try:
        tab.set_default_timeout(PAGE_DEFAULT_TIMEOUT_MILLISECONDS)
        return read_view(tab, plan)
    finally:
        tab.close()


FEED_TEXT_CHARACTERS = 500
FEED_WHO_SCRIPT = """e => {
  const link = [...e.querySelectorAll('a[href*="/in/"],a[href*="/company/"]')].find(a => a.innerText.trim());
  const id = (e.innerHTML.match(/urn:li:activity:(\\d+)/) || [])[1];
  return {who: link ? link.innerText.trim().split('\\n')[0].slice(0, 60) : '', activity: id || ''};
}"""


def collect_feed_posts(page, plan: dict, posts: dict) -> None:
    """지금 화면의 글을 모음: 광고 제외, 글마다 앞부분과 반응 수 (피드는 지나간 글을 비움)"""
    items = page.locator("[role=listitem]").filter(has=page.locator('[data-testid="expandable-text-box"]'))
    for index in range(items.count()):
        try:
            raw = items.nth(index).evaluate(ITEM_SCRIPT, timeout=ITEM_READ_TIMEOUT_MILLISECONDS)
            source = items.nth(index).evaluate(FEED_WHO_SCRIPT, timeout=ITEM_READ_TIMEOUT_MILLISECONDS)
        except Exception:  # 스크롤 중 바뀐 글
            continue
        row = features(raw, {}, plan["feed_types"])
        if row["is_promoted"] or row["key"] in posts:
            continue
        text = " ".join(raw["text"].split())
        posts[row["key"]] = {"who": source["who"], "kind": row["feed_type"], "reactions": row["reactions"], "comments": row["comments"],
                             "text": text[:FEED_TEXT_CHARACTERS] + ("…" if len(text) > FEED_TEXT_CHARACTERS else ""),
                             **({"activity": source["activity"]} if source["activity"] else {})}


def read_view(page, plan: dict) -> dict:
    """One page: open > scroll `rounds` screens > visible text (up to max_chars) and links"""
    open_read(page, plan, "main", settle=VIEW_PAGE_SETTLE_MILLISECONDS)
    if urlsplit(page.url).path.rstrip("/").startswith(VIEW_UNAVAILABLE_PATHS):
        raise StepFailed("page_unavailable", "LinkedIn has no such page", url_path=urlsplit(page.url).path)
    if plan["kind"] == "badges":
        rows = page.evaluate(BADGES_SCRIPT)
        if not rows:
            raise StepFailed("selector_drift", "no top menu found on the page", step="badges")
        return {"ok": True, "menu": rows}
    is_at_bottom, posts = False, {}
    is_feed_list = plan["kind"] == "feed" and not plan.get("as_text")
    for _ in range(plan["rounds"]):
        if is_feed_list:
            collect_feed_posts(page, plan, posts)
        is_at_bottom = scroll_down(page)
        if is_at_bottom:
            for name in VIEW_MORE_BUTTONS:
                found = visible(page.get_by_role("button", name=name, exact=True))
                if len(found) == 1:
                    found[0].click()
                    page.wait_for_timeout(SCROLL_PAUSE_MILLISECONDS)
                    is_at_bottom = False
                    break
        if is_at_bottom:
            break
    if is_feed_list:
        collect_feed_posts(page, plan, posts)
        # 글을 못 알아보면 아래 글자 읽기로 계속
        if posts:
            return {"ok": True, "posts": list(posts.values()), "is_end_reached": is_at_bottom}
    text = "\n".join(page_lines(page))
    if not text:
        raise StepFailed("selector_drift", "the page showed no text", step="view")
    scope = "main" if page.locator("main").count() else "body"
    links = page.locator(f"{scope} a[href]").evaluate_all(VIEW_LINKS_SCRIPT)
    return {"ok": True, "url_path": urlsplit(page.url).path, "title": page.title(),
            "text": text[:plan["max_chars"]], "is_cut": len(text) > plan["max_chars"], "is_end_reached": is_at_bottom,
            "links": links[:VIEW_LINK_LIMIT]}

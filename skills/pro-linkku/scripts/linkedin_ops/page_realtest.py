"""Read-only snapshots for the real-account test mode: profile sections and the composer's remembered audience.
browser.py appends this file to page_engine.py"""

COMPOSER_CLOSE_SETTLE_MILLISECONDS = 800  # 글쓰기 창을 닫은 뒤
COMPOSER_OPEN_SETTLE_MILLISECONDS = 2000  # 글쓰기 창을 연 뒤


# Each section's own words: a wrapping section holds suggestions and counts that change by themselves
SECTIONS_SCRIPT = """() => [...document.querySelectorAll('main section')].map(s => {
  let text = s.innerText;
  for (const inner of s.querySelectorAll('section')) if (inner.innerText) text = text.split(inner.innerText).join('');
  return {name: ((s.querySelector('h1,h2,h3') || s).innerText || '').split('\\n')[0].trim().slice(0, 60), text};
})"""
# Sections whose content moves by itself (counts, suggestions, ads) and says nothing about what the owner wrote
VOLATILE_SECTION = re.compile(r"analytics|resources|suggested|people (also|you may)|viewers also|also viewed|more profiles|"
                              r"you might|promoted|activity|분석|리소스|추천|광고|활동|좋아하실 만한|회원님을 위한 제안|아는 사람 찾기", re.IGNORECASE)
# Follower and connection counts grow on their own
AUDIENCE_COUNT = re.compile(r"[\d,.]+\s*[KMk만천]?\+?\s*(followers|connections)|(팔로워|1촌)\s*[\d,.]+\s*[만천]?명?\+?",
                            re.IGNORECASE)
# Whole lines of a post card that move by themselves: counts, age, reaction summaries, lazily added controls
MOVING_LINE = re.compile(r"^([\d,.]+\s*[KMk만천]?(\s*(impressions|reactions?|comments?|reposts?|노출|회))?|"
                         r"\d+\s*(s|m|h|d|w|mo|yr|초|분|시간|일|주|개월|년)\s*•.*|.*\band [\d,]+ others|"
                         r"…\s*more|show translation|번역 보기|view analytics|분석 보기|\u200b)$", re.IGNORECASE)


def authored_words(text: str) -> str:
    """What the owner wrote in a section, without the numbers around it"""
    kept = [line.strip() for line in AUDIENCE_COUNT.sub("", text).splitlines()]
    return normalize("\n".join(line for line in kept if line and not MOVING_LINE.match(line)))


COMPOSER_CLOSE_BUTTONS = ["Dismiss", "Close", "닫기"]
SECTION_STABLE_ROUNDS = 3


def section_rows(page) -> list[dict]:
    """Scroll to the bottom until the list of sections stops changing"""
    previous, stable, rows = None, 0, []
    for _ in range(POSTS_SCROLL_ROUNDS):
        is_at_bottom = scroll_down(page)
        rows = page.evaluate(SECTIONS_SCRIPT)
        stable = stable + 1 if is_at_bottom and rows == previous else 0
        previous = rows
        if stable >= SECTION_STABLE_ROUNDS:
            return rows
    raise StepFailed("baseline_incomplete", "the profile page never stopped changing", step="profile-sections")


def read_profile_sections(page, plan: dict) -> dict:
    """One hash per profile section; names and hashes leave the page, never the text"""
    open_read(page, plan, "main section")
    seen, rows = {}, []
    for section in section_rows(page):
        name = section["name"] or "unnamed"
        if VOLATILE_SECTION.search(name):
            continue
        seen[name] = seen.get(name, 0) + 1
        label = name if seen[name] == 1 else f"{name} #{seen[name]}"
        digest = hashlib.sha256(authored_words(section["text"]).encode("utf-8")).hexdigest()[:16]
        rows.append({"name": label, "hash": digest})
    if not rows:
        raise StepFailed("selector_drift", "no profile section found", step="profile-sections")
    return {"ok": True, "sections": rows}


def audience_of(page, step: dict) -> str | None:
    """Which value of this choice the composer shows now (by its button label), or None"""
    for value, labels in step["chosen"].items():
        if buttons_named(scope_of(page), labels):
            return value
    return None


def require_empty_composer(page) -> None:
    """Closing a composer that holds words would ask to discard them: stop and leave the window as it is"""
    for box in visible(scope_of(page).locator(EDITOR_SELECTOR)):
        if normalize(read_value(box)):
            raise StepFailed("leftover_text", "the composer holds an unsent draft; keep or clear it by hand",
                             step="composer")


def close_composer(page) -> None:
    """Close the empty composer without posting"""
    page.keyboard.press("Escape")
    page.wait_for_timeout(COMPOSER_CLOSE_SETTLE_MILLISECONDS)
    if top_dialog(page) is not None:  # only inside the topmost dialog: the feed behind has its own Dismiss buttons
        for button in buttons_named(scope_of(page), COMPOSER_CLOSE_BUTTONS)[:1]:
            button.click()
            page.wait_for_timeout(COMPOSER_CLOSE_SETTLE_MILLISECONDS)
    if top_dialog(page) is not None:
        raise StepFailed("composer_not_closed", "the composer is still open; check the window", step="composer")


def restore_audience(page, choices: list[dict], wanted: dict) -> None:
    """게시 범위를 '전체'로 넓힘 > 댓글 복원 > 게시 범위 복원. '1촌만'에서는 댓글 메뉴에 '누구나'가 없음 (#237)"""
    visibility = next(step for step in choices if step["param"] == "visibility")
    choose(page, visibility, {"visibility": "anyone"})
    for step in choices:
        if step is not visibility:
            choose(page, step, wanted)
    choose(page, visibility, wanted)


def read_composer_audience(page, plan: dict) -> dict:
    """Open the composer, read (and with plan['restore'] set) the remembered audience, close it empty"""
    open_read(page, plan, "button")
    opener, _ = find_one(page, plan["steps"][0])
    opener.click()
    page.wait_for_timeout(COMPOSER_OPEN_SETTLE_MILLISECONDS)
    require_empty_composer(page)
    choices = [step for step in plan["steps"] if step["do"] == "choose"]
    if plan.get("restore"):
        restore_audience(page, choices, plan["restore"])
    found = {step["param"]: audience_of(page, step) for step in choices}
    close_composer(page)
    return {"ok": True, **found}


ACCOUNT_READS["profile-sections"] = read_profile_sections
ACCOUNT_READS["composer"] = read_composer_audience

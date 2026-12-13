"""Read-only snapshots for the real-account test mode: profile sections and the composer's remembered audience.
browser.py appends this file to page_engine.py"""

SECTIONS_SCRIPT = """() => [...document.querySelectorAll('main section')].map(s => ({
  name: ((s.querySelector('h1,h2,h3') || s).innerText || '').split('\\n')[0].trim().slice(0, 60), text: s.innerText}))"""
# Sections whose content moves by itself (counts, suggestions, ads) and says nothing about what the owner wrote
VOLATILE_SECTION = re.compile(r"analytics|resources|suggested|people (also|you may)|more profiles|you might|promoted|"
                              r"activity|분석|리소스|추천|광고|활동", re.IGNORECASE)
COMPOSER_CLOSE_BUTTONS = ["Discard", "Dismiss", "Close", "삭제", "닫기"]


def read_profile_sections(page, plan: dict) -> dict:
    """One hash per profile section; names and hashes leave the page, never the text"""
    open_read(page, plan, "main section")
    seen, rows = {}, []
    for section in page.evaluate(SECTIONS_SCRIPT):
        name = section["name"] or "unnamed"
        if VOLATILE_SECTION.search(name):
            continue
        seen[name] = seen.get(name, 0) + 1
        label = name if seen[name] == 1 else f"{name} #{seen[name]}"
        rows.append({"name": label, "hash": hashlib.sha256(normalize(section["text"]).encode("utf-8")).hexdigest()[:16]})
    if not rows:
        raise StepFailed("selector_drift", "no profile section found", step="profile-sections")
    return {"ok": True, "sections": rows}


def audience_of(page, step: dict) -> str | None:
    """Which value of this choice the composer shows now (by its button label), or None"""
    for value, labels in step["chosen"].items():
        if buttons_named(scope_of(page), labels):
            return value
    return None


def close_composer(page) -> None:
    """Close the empty composer without posting; a draft prompt is answered with Discard"""
    page.keyboard.press("Escape")
    page.wait_for_timeout(800)
    if top_dialog(page) is not None:  # only inside the topmost dialog: the feed behind has its own Dismiss buttons
        for button in buttons_named(scope_of(page), COMPOSER_CLOSE_BUTTONS)[:1]:
            button.click()
            page.wait_for_timeout(800)
    if top_dialog(page) is not None:
        raise StepFailed("composer_not_closed", "the composer is still open; check the window", step="composer")


def read_composer_audience(page, plan: dict) -> dict:
    """Open the composer, read (and with plan['restore'] set) the remembered audience, close it empty"""
    open_read(page, plan, "button")
    opener, _ = find_one(page, plan["steps"][0])
    opener.click()
    page.wait_for_timeout(1000)
    choices = [step for step in plan["steps"] if step["do"] == "choose"]
    if plan.get("restore"):
        for step in choices:
            choose(page, step, plan["restore"])
    found = {step["param"]: audience_of(page, step) for step in choices}
    close_composer(page)
    return {"ok": True, **found}


ACCOUNT_READS["profile-sections"] = read_profile_sections
ACCOUNT_READS["composer"] = read_composer_audience

"""Find the one element of a step: by label name, else (text boxes of a profile form) by the text it holds now"""
from __future__ import annotations

BY_VALUE = "(value)"
TEXT_BOXES = "textarea, input[type=text], input:not([type]), [contenteditable=true]"
MULTILINE_BOXES = "textarea, [contenteditable=true]"


def with_known(step: dict, known: dict) -> dict:
    """The step plus the text its box holds now, for steps that allow finding by value"""
    param = step.get("param")
    return {**step, "known": known[param]} if step.get("is_found_by_value") and param in known else step


def find_by_value(page, step: dict):
    """Exactly one visible box of the form holding the known text; an empty one only as the only multi-line box"""
    if "known" not in step:
        return None
    place = scope_of(page)
    if place is page:  # (대화상자가 없으면) 폼 안의 칸만
        place = page.locator("form")
    wanted = normalize(step["known"])
    if wanted:
        boxes = [box for box in visible(place.locator(TEXT_BOXES)) if normalize(read_value(box)) == wanted]
    else:
        boxes = visible(place.locator(MULTILINE_BOXES))
        boxes = [box for box in boxes if not normalize(read_value(box))] if len(boxes) == 1 else []
    return boxes[0] if len(boxes) == 1 else None


def is_other_form_address(url: str, plan: dict) -> bool:
    """A redirect to another edit form of the own profile; the box is still matched by name or known text"""
    path = urlsplit(url).path
    return path.startswith("/in/") and "/edit/" in path and any(s.get("is_found_by_value") for s in plan["steps"])


def matches(place, step: dict, pattern) -> list:
    if step.get("do") == "select":
        return [element for element in visible(place.locator("select"))
                if any(pattern.match(text) for text in element.evaluate(SELECT_NAME_SCRIPT))]
    if step.get("role") == "text":
        return visible(place.get_by_text(pattern))
    if step.get("role"):
        found = visible(place.get_by_role(step["role"], name=pattern))
        if found or step["role"] != "textbox":
            return found
        # Some editors name themselves only with a placeholder, which is not part of the accessible name
        return [element for element in visible(place.get_by_role("textbox"))
                if pattern.match(element.get_attribute("aria-placeholder") or "")]
    return visible(place.get_by_label(pattern))


def find_one(page, step: dict, wait: float = STEP_WAIT_SECONDS):
    """(element, the name that matched) — exactly one visible match for the first name that matches anything"""
    deadline = time.time() + wait
    while True:
        check_protection(page)  # (every pass while waiting)
        place = scope_of(page)
        for name in step["names"]:
            found = matches(place, step, names_pattern(name))
            if "index" in step:
                if len(found) > step["index"]:
                    return found[step["index"]], name
            elif len(found) == 1:
                return found[0], name
            elif len(found) > 1:
                if box := find_by_value(page, step):
                    return box, BY_VALUE
                raise StepFailed("ambiguous", f"{len(found)} elements are named {name!r}", step=step.get("id"),
                                 candidates=page.evaluate(CANDIDATES_SCRIPT))
        if time.time() > deadline:
            if box := find_by_value(page, step):  # 이름으로 못 찾은 칸: 알고 있는 현재 글로 찾음
                return box, BY_VALUE
            raise StepFailed("selector_drift", f"nothing named {step['names']} on the page", step=step.get("id"),
                             candidates=page.evaluate(CANDIDATES_SCRIPT))
        page.wait_for_timeout(ELEMENT_POLL_MILLISECONDS)


# 미리보기 그림의 내용 지문: 넣은 파일과 같은 순서인지 확인
# Run on a locator: the real composer sits in a shadow root that document queries do not enter
SHOWN_HASHES_SCRIPT = """async elements => Promise.all(elements
  .filter(e => e.tagName === 'IMG' && e.getClientRects().length).map(async e => {
    try {
      const bytes = await (await fetch(e.currentSrc || e.src)).arrayBuffer();
      return [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(b => b.toString(16).padStart(2, '0')).join('');
    } catch (error) { return ''; }
  }))"""


def hidden_count(scope) -> int:
    """Pictures behind a "+N" tile"""
    more = scope.get_by_text(re.compile(r"^\s*\+\s?\d{1,2}\s*$"))
    return max((int(re.sub(r"\D", "", tile.inner_text())) for tile in visible(more)), default=0)


def read_order(page, step: dict, plan: dict) -> None:
    """Stop when the previews show the files in another order; previews the site redrew cannot be compared"""
    wanted = plan["image_hashes"]
    shown = [digest for digest in page.locator(PREVIEW_SELECTOR).evaluate_all(SHOWN_HASHES_SCRIPT) if digest in wanted]
    # The editor repeats the selected picture large before the thumbnails: the last appearance is the thumbnail
    shown = list(dict.fromkeys(reversed(shown)))[::-1]
    plan["order_read"] = "same" if shown == wanted else "not_checked"
    if shown != [digest for digest in wanted if digest in shown]:
        raise StepFailed("picture_order", "the pictures show in another order; nothing was published", step=step["id"])

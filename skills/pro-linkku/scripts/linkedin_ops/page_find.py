"""Find the one element of a step: by label name, else (text boxes of a profile form) by the text it holds now"""
from __future__ import annotations

BY_VALUE = "(value)"
TEXT_BOXES = "textarea, input[type=text], input:not([type]), [contenteditable=true]"
MULTILINE_BOXES = "textarea, [contenteditable=true]"
# Only what --names can find again: aria-label, aria-labelledby, or the words of its <label> without what the boxes inside hold
BOX_LABEL_SCRIPT = """(e) => {
  const words = [...(e.labels || [])].map(label => {
    const copy = label.cloneNode(true);
    copy.querySelectorAll('textarea,input,select,[contenteditable=true]').forEach(n => n.remove());
    return copy.textContent.trim();
  });
  const by = (e.getAttribute('aria-labelledby') || '').split(' ').map(id => document.getElementById(id)?.textContent.trim()).filter(Boolean).join(' ');
  return [by, e.getAttribute('aria-label'), ...words].find(Boolean) || '';
}"""


def with_known(step: dict, known: dict) -> dict:
    """The step plus the text its box holds now, for steps that allow finding by value"""
    param = step.get("param")
    return {**step, "known": known[param]} if step.get("is_found_by_value") and param in known else step


def find_by_value(page, step: dict):
    """Exactly one visible box of the form holding the known text; an empty one only as the only multi-line box"""
    if "named" in step:  # (--names: 목록에 보여 준 이름 그대로 찾음, 글로 대신 고르지 않음)
        boxes = [box for box in form_boxes(page, TEXT_BOXES) if box.evaluate(BOX_LABEL_SCRIPT).casefold() == step["named"].casefold()]
        return boxes[0] if len(boxes) == 1 else None
    if "known" not in step:
        return None
    wanted = normalize(step["known"])
    if not wanted and step.get("needs_text"):  # (빈 칸은 알아볼 것이 없음: 추측하지 않음)
        return None
    if wanted:
        boxes = [box for box in form_boxes(page, TEXT_BOXES) if normalize(read_value(box)) == wanted]
    else:
        boxes = form_boxes(page, MULTILINE_BOXES)
        boxes = [box for box in boxes if not normalize(read_value(box))] if len(boxes) == 1 else []
    return boxes[0] if len(boxes) == 1 else None


def form_boxes(page, selector: str) -> list:
    """The visible boxes of the open form: of the dialog, else of the page's forms"""
    place = scope_of(page)
    return visible((page.locator("form") if place is page else place).locator(selector))


def listed_boxes(page) -> list[dict]:
    """What the agent needs to name the right box: the label it has, its kind, the text it holds now"""
    return [{"label": box.evaluate(BOX_LABEL_SCRIPT), "kind": box.evaluate("e => e.isContentEditable ? 'editor' : e.tagName.toLowerCase()"),
             "text": read_value(box)} for box in form_boxes(page, TEXT_BOXES)]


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

"""Comments of one post: finding exactly one and opening its reply box. browser.py appends this file to page_engine.py"""

# A comment's own words: without the replies nested in it and without any input box
OWN_TEXT_SCRIPT = """(el, selectors) => {
  let text = el.innerText;
  el.querySelectorAll(selectors + ',[contenteditable=true],textarea').forEach(n => {
    if (n.innerText) text = text.replace(n.innerText, '');
  });
  return text;
}"""


def comment_containers(page, selectors: list[str]):
    return page.locator(", ".join(selectors))


def read_comments(page, selectors: list[str]) -> list[str]:
    # A container that only wraps another one has no words of its own and drops out
    own = [normalize(e.evaluate(OWN_TEXT_SCRIPT, ", ".join(selectors))) for e in visible(comment_containers(page, selectors))]
    return [text[:500] for text in own if text]


def is_comment_of(text: str, author: str, quote: str) -> bool:
    """The author name stands on its own line at the top, and the quoted words come after it"""
    lines = [line.strip() for line in normalize(text).lower().split("\n") if line.strip()]
    for position, line in enumerate(lines[:3]):
        if line == author or line.startswith(author + " •"):
            return quote in "\n".join(lines[position + 1:])
    return False


def find_comment(page, step: dict, values: dict):
    """The one comment written by that author with those words; nested replies count as their own comments"""
    author, quote = normalize(values["author"]).lower(), normalize(values["quote"]).lower()
    selectors = ", ".join(step["selectors"])
    found = [element for element in visible(comment_containers(page, step["selectors"]))
             if is_comment_of(element.evaluate(OWN_TEXT_SCRIPT, selectors), author, quote)]
    if len(found) != 1:
        raise StepFailed("comment_not_unique" if found else "comment_not_found",
                         f"{len(found)} comments match that author and quote", step=step.get("id"),
                         comments=read_comments(page, step["selectors"])[:20])
    return found[0]


# 지금 커서가 있는 요소의 모양 (태그, 역할, 편집 가능 여부)
FOCUSED_SHAPE_SCRIPT = """() => { const e = document.activeElement; return e ? [e.tagName, e.getAttribute('role'),
  e.getAttribute('contenteditable'), e.getAttribute('aria-label')] : null }"""


def innermost(elements: list) -> list:
    """겹친 편집 상자(감싼 상자 + 안쪽 상자)는 안쪽만"""
    return [outer for outer in elements
            if not any(outer is not inner and outer.evaluate("(a, b) => a.contains(b)", inner.element_handle()) for inner in elements)]


# 글의 댓글 상자는 늦게 그려짐 (실제 사이트): 답글 상자와 함께 새 상자로 세지 않도록 먼저 기다림 (#305)
POST_BOX_WAIT_MILLISECONDS = 8000
POST_BOX_SETTLE_MILLISECONDS = 1500


def wait_for_post_box(page) -> None:
    try:
        page.locator(EDITOR_SELECTOR).first.wait_for(timeout=POST_BOX_WAIT_MILLISECONDS)
    except Exception:  # 댓글 상자가 없는 화면: 그대로 진행
        return
    page.wait_for_timeout(POST_BOX_SETTLE_MILLISECONDS)


def open_reply(page, step: dict, values: dict):
    """Press Reply under that comment and return the text box that appears"""
    page.wait_for_selector(", ".join(step["selectors"]), timeout=STEP_WAIT_SECONDS * 1000)
    comment = find_comment(page, step, values)
    wait_for_post_box(page)
    before = [element.element_handle() for element in visible(page.locator(EDITOR_SELECTOR))]
    buttons = []
    for name in step["names"]:
        buttons = visible(comment.get_by_role("button", name=names_pattern(name)))
        if buttons:
            break
    if not buttons:
        raise StepFailed("not_found", "that comment has no Reply button", step=step.get("id"))
    buttons[0].click()  # a comment's own button comes before those of the replies nested in it
    deadline = time.time() + STEP_WAIT_SECONDS
    new = []
    while time.time() < deadline:
        new = innermost([element for element in visible(page.locator(EDITOR_SELECTOR))
                         if not any(element.evaluate("(a, b) => a === b", old) for old in before)])
        if len(new) == 1:
            return new[0]
        page.wait_for_timeout(ELEMENT_POLL_MILLISECONDS)
    # 실패 원인 확인용: 나타난 창의 모양만 남기고 글자는 남기지 않음
    raise StepFailed("not_found", "no single reply box appeared", step=step.get("id"), new_boxes=len(new),
                     boxes_before=len(before), focused=page.evaluate(FOCUSED_SHAPE_SCRIPT))

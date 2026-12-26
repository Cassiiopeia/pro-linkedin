"""Audience choices of a new post and removal of one's own posts and comments. browser.py appends this file to page_engine.py"""

MENU_SETTLE_MILLISECONDS = 1000  # 메뉴·목록을 여닫은 뒤
OWN_POST_SETTLE_MILLISECONDS = 1500  # 내 글 메뉴를 누르기 전
FIELD_VALUE_POLL_MILLISECONDS = 500  # 칸에 글이 들어갔는지 다시 보는 간격
POST_PAGE_SETTLE_MILLISECONDS = 2500  # 글 화면이 올라오는 시간


# Press the option whose first line is one of the labels: a radio inside a box, else a button-like element
PICK_OPTION_SCRIPT = """(root, labels) => {
  const wanted = labels.map(l => l.toLowerCase());
  const first = e => ((e.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean)[0] || '').toLowerCase();
  for (const radio of root.querySelectorAll('input[type=radio]')) {
    let box = radio;
    while (box !== root && !(box.innerText || '').trim()) box = box.parentElement;
    if (wanted.includes(first(box))) { radio.click(); return true; }
  }
  for (const el of root.querySelectorAll('[role=radio],[role=menuitemradio],[role=menuitem],[role=button],button')) {
    if (el.getClientRects().length && wanted.includes(first(el))) { el.click(); return true; }
  }
  return false;
}"""
DIALOG_STAMP_ATTRIBUTE = "data-pl-confirm"
ACTIVITY_LINK = "a[href*='urn:li:activity:{}/']"
SCROLL_TRIES = 6


def buttons_named(place, names: list[str]) -> list:
    for name in names:
        found = visible(place.get_by_role("button", name=names_pattern(name)))
        if found:
            return found
    return []


def buttons_containing(place, words: list[str]) -> list:
    pattern = re.compile("|".join(re.escape(word) for word in words), re.IGNORECASE)
    return visible(place.get_by_role("button", name=pattern))


# Radios of the open list and the first line of the checked one's box (lower case; null when none is checked)
CHECKED_OPTION_SCRIPT = """root => {
  const radios = [...root.querySelectorAll('input[type=radio],[role=radio],[role=menuitemradio]')];
  const first = e => ((e.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean)[0] || '').toLowerCase();
  const checked = radios.find(r => r.checked || r.getAttribute('aria-checked') === 'true');
  let box = checked;
  while (box && box !== root && !(box.innerText || '').trim()) box = box.parentElement;
  return {radios: radios.length, checked: box ? first(box) : null};
}"""


def close_choice_list(page, step: dict) -> None:
    """Leave the list the way a person does: its own Done button, else Escape (the composer stays open)"""
    done = buttons_named(scope_of(page), step.get("done", []))
    if done:
        done[0].click()
    else:
        page.keyboard.press("Escape")
    page.wait_for_timeout(MENU_SETTLE_MILLISECONDS)


def radio_agrees(page, step: dict, wanted: str) -> bool:
    """Reopen the list and read the checked radio; a list without radios has nothing to contradict the label"""
    opener, _ = find_one(page, {"id": step["id"], "role": "button", "names": step["openers"]})
    opener.click()
    page.wait_for_timeout(MENU_SETTLE_MILLISECONDS)
    panel = top_dialog(page)
    if panel is None:
        raise StepFailed("option_not_found", f"{step['param']}: the list did not open", step=step["id"])
    state = panel.evaluate(CHECKED_OPTION_SCRIPT)
    close_choice_list(page, step)
    return not state["radios"] or state["checked"] in [label.lower() for label in step["options"][wanted]]


def choose(page, step: dict, values: dict) -> None:
    """Set one audience choice, then check that the button label and the checked radio both show it"""
    wanted = values[step["param"]]
    if not buttons_named(scope_of(page), step["chosen"][wanted]):
        pick_audience_option(page, step, wanted)
    if not buttons_named(scope_of(page), step["chosen"][wanted]):
        raise StepFailed("choice_not_set", f"the page does not show {step['param']} = {wanted}", step=step["id"])
    if not radio_agrees(page, step, wanted):
        raise StepFailed("choice_mismatch", f"{step['param']}: the button says {wanted} but another option is checked",
                         step=step["id"])


def pick_audience_option(page, step: dict, wanted: str) -> None:
    opener, _ = find_one(page, {"id": step["id"], "role": "button", "names": step["openers"]})
    opener.click()
    page.wait_for_timeout(MENU_SETTLE_MILLISECONDS)
    panel = top_dialog(page)
    if panel is None or not panel.evaluate(PICK_OPTION_SCRIPT, step["options"][wanted]):
        raise StepFailed("option_not_found", f"{step['param']}: {wanted} is not offered", step=step["id"])
    page.wait_for_timeout(MENU_SETTLE_MILLISECONDS)
    if not buttons_named(scope_of(page), step["chosen"][wanted]):
        done = buttons_named(scope_of(page), step.get("done", []))
        if done:
            done[0].click()
            page.wait_for_timeout(MENU_SETTLE_MILLISECONDS)


def choice_mismatches(page, plan: dict) -> list[str]:
    """Choices whose label is not shown exactly once or whose checked radio disagrees; any of them stops the publish"""
    wrong = []
    for step in plan["steps"]:
        if step["do"] != "choose" or step["param"] not in plan["values"]:
            continue
        wanted = plan["values"][step["param"]]
        if len(buttons_named(scope_of(page), step["chosen"][wanted])) != 1 or not radio_agrees(page, step, wanted):
            wrong.append(step["param"])
    return wrong


def post_item(page, activity: str):
    return page.locator("[role=listitem]").filter(has=page.locator(ACTIVITY_LINK.format(activity)))


def open_post_menu(page, step: dict, values: dict) -> None:
    """The menu of the one own post with that id, after its words are checked against the quote"""
    item = post_item(page, values["activity"])
    page.wait_for_timeout(OWN_POST_SETTLE_MILLISECONDS)
    for _ in range(SCROLL_TRIES):
        if item.count():
            break
        scroll_down(page)
    if item.count() != 1:
        raise StepFailed("post_not_found", "that post is not in the list of your posts", step=step["id"])
    if normalize(values["quote"]).lower() not in normalize(item.inner_text()).lower():
        raise StepFailed("quote_mismatch", "the post does not contain the quoted words", step=step["id"])
    buttons = buttons_containing(item, step["names"])
    if len(buttons) != 1:
        raise StepFailed("selector_drift", "the post has no single menu button", step=step["id"])
    buttons[0].click()
    page.wait_for_timeout(MENU_SETTLE_MILLISECONDS)


LINK_IN_TEXT = re.compile(r"https?://\S+")
MENTION_SELECTOR = "[contenteditable='false'], [data-type='mention'], a[href*='/in/'], a[href*='/company/']"


def post_page_url(plan: dict, activity: str) -> str:
    return f"{plan['base']}/feed/update/urn:li:activity:{activity}/"


def bare_words(text: str) -> str:
    """공백과 링크 주소를 뺀 글자 (LinkedIn 은 링크를 짧은 주소로 보여 줌)"""
    return re.sub(r"\s+", "", LINK_IN_TEXT.sub("", text))


def holds_words(shown: str, text: str) -> bool:
    """링크 앞뒤로 나눈 글이 모두 보이는지 (화면의 링크 표시는 원래 글과 다름)"""
    squeezed = re.sub(r"\s+", "", shown)
    return all(re.sub(r"\s+", "", part) in squeezed for part in LINK_IN_TEXT.split(text))


def is_same_words(shown: str, wanted: str) -> bool:
    return bool(bare_words(wanted)) and bare_words(shown) == bare_words(wanted)


def open_post_editor(page, step: dict, values: dict):
    """The box of the edit window, only when it holds the text that was read before"""
    deadline = time.time() + STEP_WAIT_SECONDS
    boxes: list = []
    while time.time() < deadline:
        boxes = visible(scope_of(page).locator(EDITOR_SELECTOR)) if top_dialog(page) else []
        if len(boxes) == 1 and is_same_words(read_value(boxes[0]), values[step["must_show"]]):
            break
        page.wait_for_timeout(FIELD_VALUE_POLL_MILLISECONDS)
    if len(boxes) != 1:
        raise StepFailed("not_found", "the edit window has no single text box", step=step["id"])
    if not is_same_words(read_value(boxes[0]), values[step["must_show"]]):
        raise StepFailed("text_changed", "the post does not hold the text that was read before; nothing was changed", step=step["id"])
    # 통째로 다시 쓰면 사람·회사 태그가 풀림
    if boxes[0].locator(MENTION_SELECTOR).count():
        raise StepFailed("has_mentions", "the post tags a person or company; rewriting the text would remove the tag", step=step["id"])
    return boxes[0]


def post_shows_text(page, plan: dict) -> bool:
    """Saved: the post's own page holds the new text"""
    seen = read_post(page, post_page_url(plan, plan["values"]["activity"]))
    text, before = plan["values"]["text"], plan["values"]["before"]
    # 줄이기만 한 글은 저장 전 글에도 들어 있음: 옛 글이 사라진 것까지 확인
    if holds_words(seen["text"], text) and not (holds_words(before, text) and holds_words(seen["text"], before)):
        plan["post_page_read"] = seen
        return True
    return False


def open_comment_menu(page, step: dict, values: dict) -> None:
    page.wait_for_selector(", ".join(step["selectors"]), timeout=STEP_WAIT_SECONDS * 1000)
    comment = find_comment(page, step, values)
    comment.hover()
    buttons = buttons_containing(comment, step["names"])
    if not buttons:
        raise StepFailed("selector_drift", "that comment has no options button", step=step["id"])
    buttons[0].click()  # a comment's own button comes before those of the replies nested in it
    page.wait_for_timeout(MENU_SETTLE_MILLISECONDS)


def confirm_dialog(page):
    """A delete is only confirmed inside a dialog, never by a button somewhere on the page"""
    deadline = time.time() + STEP_WAIT_SECONDS
    while top_dialog(page) is None:
        if time.time() > deadline:
            raise StepFailed("wrong_view", "no confirmation window opened; nothing was pressed", step="final")
        page.wait_for_timeout(ELEMENT_POLL_MILLISECONDS)
    return top_dialog(page)


def matching_comments(page, plan: dict) -> int:
    success = plan["success"]
    selectors = ", ".join(success["selectors"])
    author, quote = (normalize(plan["values"][key]).lower() for key in ("author", "quote"))
    return sum(is_comment_of(element.evaluate(OWN_TEXT_SCRIPT, selectors), author, quote)
               for element in visible(comment_containers(page, success["selectors"])))


POST_NOT_FOUND = re.compile(r"post (was )?not found|this post (cannot|can.t) be displayed|게시물을 찾을 수 없습니다", re.IGNORECASE)


def post_is_gone(page, plan: dict) -> bool:
    """Gone only when the reloaded list lacks it and the post's own page says so (an older post is below the first screen)"""
    other = page.context.new_page()
    try:
        other.goto(plan["base"] + plan["url"], wait_until="domcontentloaded")
        check_login(other)
        other.wait_for_timeout(PAGE_CONTENT_SETTLE_MILLISECONDS)
        if other.locator(ACTIVITY_LINK.format(plan["values"]["activity"])).count():
            return False
        other.goto(post_page_url(plan, plan["values"]["activity"]), wait_until="domcontentloaded")
        other.wait_for_timeout(POST_PAGE_SETTLE_MILLISECONDS)
        return bool(POST_NOT_FOUND.search(" ".join(other.inner_text("body").split())))
    finally:
        other.close()

"""Runs on the open page: follows recipe steps.

Every locator must match exactly one visible element; nothing is guessed. The final button is pressed only in
`submit` mode, after the marked fields are read back and match the approved values.
"""
from __future__ import annotations

import base64
import hashlib
import json
import random
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

FIELD_ATTRIBUTE = "data-pl-field"
UPLOAD_ATTRIBUTE = "data-pl-upload"
STAMP_ATTRIBUTE = "data-pl-draft"
PREVIEW_SELECTOR = "img[src^='blob:'], img[src^='data:'], video, canvas"
EVIDENCE_CHARS = 80
STEP_WAIT_SECONDS = 12
SUCCESS_WAIT_SECONDS = 20
LOGIN_PATHS = ("/login", "/authwall", "/checkpoint", "/uas/", "/signup")
# LinkedIn's own security check of the browser: the page address is on the protection host or a challenge path
PROTECTION_HOST_SUFFIXES = ("protechts.net",)
PROTECTION_PATHS = ("/checkpoint/challenge",)
# The messaging pop-up at the bottom is a dialog too and never belongs to an action
DIALOG_SELECTOR = ("[role=dialog]:not(.msg-overlay-container *):visible, "
                   "dialog[open]:not(.msg-overlay-container *):visible")
EDITOR_SELECTOR = "[role=textbox], textarea, [contenteditable=true]"
CANDIDATES_SCRIPT = """() => [...new Set([...document.querySelectorAll(
  'button,[role=button],[role=menuitem],[role=textbox],input,textarea,select,label')]
  .filter(n => n.offsetParent !== null || getComputedStyle(n).position === 'fixed')
  .map(n => (n.getAttribute('aria-label') || n.getAttribute('placeholder') || n.innerText || '').trim().slice(0, 60))
  .filter(Boolean))].slice(0, 60)"""


# A select's own label: the text of its label without the options inside it
SELECT_NAME_SCRIPT = """(e) => {
  const texts = [e.getAttribute('aria-label') || ''];
  for (const label of e.labels || []) {
    const copy = label.cloneNode(true);
    copy.querySelectorAll('select,option').forEach(n => n.remove());
    texts.push(copy.textContent);
  }
  return texts.map(t => (t || '').trim()).filter(Boolean);
}"""


class StepFailed(Exception):
    def __init__(self, code: str, message: str, **details):
        super().__init__(message)
        self.code, self.details = code, details


def scope_of(page):
    """The topmost visible dialog, else the whole page"""
    shown = visible(page.locator(DIALOG_SELECTOR))  # the live feed keeps empty hidden dialogs after the open one (#42)
    return shown[-1] if shown else page


def names_pattern(name: str):
    """A label matches in full, ignoring a trailing required mark, ellipsis or full stop"""
    escaped = re.escape(name).replace("/", "\\/")  # a bare slash ends the pattern when Playwright writes it as /.../
    return re.compile(rf"^\s*{escaped}\s*(\*|…|\.\.\.|\.)?\s*$", re.IGNORECASE)


def visible(locator) -> list:
    return [locator.nth(i) for i in range(locator.count()) if locator.nth(i).is_visible()]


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
                raise StepFailed("ambiguous", f"{len(found)} elements are named {name!r}", step=step.get("id"))
        if time.time() > deadline:
            raise StepFailed("selector_drift", f"nothing named {step['names']} on the page", step=step.get("id"),
                             candidates=page.evaluate(CANDIDATES_SCRIPT))
        page.wait_for_timeout(300)


def normalize(text: str) -> str:
    """Rich editors add blank lines between paragraphs; compare without them"""
    return re.sub(r"\n\s*\n+", "\n", (text or "").replace("\xa0", " ")).strip()


def read_value(element) -> str:
    return element.evaluate("(e) => ['INPUT','TEXTAREA','SELECT'].includes(e.tagName) ? e.value : e.innerText")


def mark(element, name: str) -> None:
    element.evaluate("(e, [a, v]) => e.setAttribute(a, v)", [FIELD_ATTRIBUTE, name])


def upload(page, step: dict, plan: dict) -> None:
    """Put the file in and wait for the page to show a preview of it"""
    inputs = page.locator("input[type=file]")
    deadline = time.time() + STEP_WAIT_SECONDS
    while not inputs.count() and time.time() < deadline:
        page.wait_for_timeout(300)
    if not inputs.count():
        raise StepFailed("not_found", "no file input appeared", step=step["id"])
    previews = len(visible(page.locator(PREVIEW_SELECTOR)))
    inputs.nth(inputs.count() - 1).set_input_files(plan["image"])
    deadline = time.time() + STEP_WAIT_SECONDS
    while len(visible(page.locator(PREVIEW_SELECTOR))) <= previews:
        if time.time() > deadline:
            raise StepFailed("image_not_shown", "the page shows no preview of the image", step=step["id"])
        page.wait_for_timeout(300)
    page.evaluate("([a, v]) => document.body.setAttribute(a, v)", [UPLOAD_ATTRIBUTE, plan["image_hash"]])


def select_option(element, step: dict, wanted: str) -> None:
    options = element.evaluate("(e) => [...e.options].map(o => [o.value, o.text.trim()])")
    match = next((value for value, _ in options if value == wanted), None) or \
        next((value for value, text in options if text == wanted), None)
    if match is None:
        raise StepFailed("option_not_found", f"{step['param']}: {wanted} is not offered", step=step["id"],
                         offered=[text for value, text in options if value][:60],
                         next="ask the user for one of the offered values, or prepare again without this field")
    element.select_option(match)


def top_dialog(page):
    dialogs = visible(page.locator(DIALOG_SELECTOR))
    return dialogs[-1].element_handle() if dialogs else None


def require_media_window(page, step: dict, state: dict) -> None:
    """Proof that Save belongs to the media window: a new dialog, or one showing the file just picked.
    Without it, Save could save the profile entry itself"""
    current = top_dialog(page)
    before = state.get("form_dialog")
    is_new = current is not None and (before is None or not current.evaluate("(a, b) => a === b", before))
    has_profile_boxes = current is not None and current.query_selector(
        f"[{FIELD_ATTRIBUTE}]:not([{FIELD_ATTRIBUTE}='media_title'])") is not None
    if current is None or has_profile_boxes or not (is_new or current.query_selector(PREVIEW_SELECTOR)):
        raise StepFailed("wrong_view", "the media window did not open; nothing was saved", step=step["id"])


def show_editor(page, step: dict) -> None:
    """Open the comment box when the page hides it; nothing is typed yet, so this press sends nothing"""
    page.wait_for_timeout(1500)
    if visible(page.locator(EDITOR_SELECTOR)):
        return
    for name in step["names"]:
        buttons = visible(page.get_by_role("button", name=names_pattern(name)))
        if len(buttons) == 1:
            buttons[0].click()
            return


def run_step(page, step: dict, plan: dict, state: dict) -> None:
    values, action, param = plan["values"], step["do"], step.get("param")
    needed = step.get("if_param")
    if needed and not (plan.get("image") if needed == "image" else needed in values):
        return
    if param and param not in values:
        return
    if step.get("in_media_window"):
        require_media_window(page, step, state)
    if step.get("opens_dialog"):
        state["form_dialog"] = top_dialog(page)
    if step.get("without_buttons"):
        if any(visible(scope_of(page).get_by_role("button", name=names_pattern(n))) for n in step["names"]):
            raise StepFailed("leftover_attachment", "the composer already holds an attachment; remove it first",
                             step=step["id"])
        return
    if step.get("when_no_editor"):
        show_editor(page, step)
        return
    if action == "upload":
        upload(page, step, plan)
        return
    if action == "open_reply":
        state["editor"] = open_reply(page, step, values)
        return
    if action == "choose":
        choose(page, step, values)
        return
    if action == "open_post_menu":
        open_post_menu(page, step, values)
        return
    if action == "open_comment_menu":
        open_comment_menu(page, step, values)
        return
    if action == "set_switch":
        state.setdefault("switches", {})[step["id"]] = set_switch_off(page, step)
        return
    if action == "fill_editor" and state.get("editor") is not None:
        element = state["editor"]
    else:
        element, state["matched"][step["id"]] = find_one(page, step)
    if action == "expect_value":  # the form must show the entry the user named (before anything is deleted)
        if normalize(read_value(element)) != normalize(values[param]):
            raise StepFailed("entry_mismatch", "the form shows another entry than the one named; nothing was pressed", step=step["id"])
        return
    if action == "click":
        element.click()
        page.wait_for_timeout(500)
        return
    if action == "select":
        select_option(element, step, values[param])
    else:
        if step.get("must_be_empty") and normalize(read_value(element)) not in ("", normalize(values[param])):
            raise StepFailed("leftover_text", "the box already holds unsent text; keep or clear it first",
                             step=step["id"])
        if action == "fill_editor":
            element.click()
        element.fill(values[param])
        if action == "fill" and param in plan.get("not_kept", []):
            # The box closes with its sub-dialog, so it can only be checked now
            if normalize(read_value(element)) != normalize(values[param]):
                raise StepFailed("values_differ", "the box does not hold the approved value", fields=[param])
    mark(element, param)


def set_switch_off(page, step: dict) -> str:
    """Share-with-network style switch: always ends unchecked; answers "off", or "absent" for an optional one"""
    try:
        switch, _ = find_one(page, step, wait=2)
    except StepFailed:
        if step.get("optional"):
            return "absent"
        raise
    if switch.is_checked():
        switch.click()
        page.wait_for_timeout(400)
        if switch.is_checked():
            raise StepFailed("switch_not_off", "the share-with-network switch could not be turned off; nothing was pressed",
                             step=step["id"])
    return "off"


def check_protection(page) -> None:
    """Stop at once on LinkedIn's security check; never retried, never worked around"""
    address = urlsplit(page.url)
    if (address.hostname or "").endswith(PROTECTION_HOST_SUFFIXES) or address.path.startswith(PROTECTION_PATHS):
        raise StepFailed("protection_check", "LinkedIn is checking this browser; nothing was sent and nothing is "
                         "retried. Look at the window yourself, wait some hours before trying again",
                         url_path=address.path)


def check_login(page) -> None:
    check_protection(page)
    path = urlsplit(page.url).path
    if any(path.startswith(prefix) for prefix in LOGIN_PATHS):
        raise StepFailed("not_logged_in", "LinkedIn is asking to sign in", url_path=path)


def page_key(url: str) -> str:
    """Path to compare: LinkedIn replaces /in/me/ with the member's own name"""
    return re.sub(r"^/in/[^/]+", "/in/me", urlsplit(url).path).rstrip("/")


def kept_fields(plan: dict) -> list[str]:
    return [name for name in plan["values"] if name not in plan.get("not_kept", [])]


def mismatches(page, plan: dict) -> list[str]:
    """Fields whose box is gone or holds something other than the approved value"""
    wrong = choice_mismatches(page, plan)
    chosen = {step["param"] for step in plan["steps"] if step["do"] == "choose"}
    for name in [field for field in kept_fields(plan) if field not in chosen]:
        marked = page.locator(f"[{FIELD_ATTRIBUTE}='{name}']")
        if not marked.count() or normalize(read_value(marked.first)) != normalize(plan["values"][name]):
            wrong.append(name)
    if plan.get("image") and page.evaluate("(a) => document.body.getAttribute(a)", UPLOAD_ATTRIBUTE) != plan["image_hash"]:
        wrong.append("image")
    return wrong


def final_button(page, plan: dict):
    final = plan["final"]
    if final.get("needs_dialog"):
        confirm_dialog(page)
    if not final.get("near_editor"):
        return find_one(page, final)
    level = page.locator(f"[{FIELD_ATTRIBUTE}='{plan['editor_param']}']").first
    for _ in range(8):
        level = level.locator("xpath=..")
        for name in final["names"]:
            found = visible(level.get_by_role("button", name=names_pattern(name)))
            if len(found) == 1:
                return found[0], name
    raise StepFailed("not_found", "no send button next to the text box", step="final",
                     candidates=page.evaluate(CANDIDATES_SCRIPT))


# 증거 캡처: 사진과 지정한 단어가 든 요소를 잠깐 가렸다가 되돌림
MASK_SCRIPT = """words => {
  const hide = el => { el.setAttribute('data-pl-mask', el.style.visibility); el.style.visibility = 'hidden'; };
  document.querySelectorAll('img,video').forEach(hide);
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), found = [];
  for (let node; (node = walker.nextNode());)
    if (words.some(word => node.nodeValue.toLowerCase().includes(word.toLowerCase()))) found.push(node.parentElement);
  found.forEach(hide);
}"""
UNMASK_SCRIPT = """() => document.querySelectorAll('[data-pl-mask]').forEach(el => {
  el.style.visibility = el.getAttribute('data-pl-mask'); el.removeAttribute('data-pl-mask'); })"""


def screenshot(page, plan: dict) -> str | None:
    if not plan.get("screenshot"):
        return None
    if plan.get("mask_words") is None:
        page.screenshot(path=plan["screenshot"])
    else:
        page.evaluate(MASK_SCRIPT, plan["mask_words"])
        try:
            page.screenshot(path=plan["screenshot"])
        finally:
            page.evaluate(UNMASK_SCRIPT)
    return plan["screenshot"]


def fill(page, plan: dict) -> dict:
    # Keeps the system file dialog closed; files are set on the input directly
    page.on("filechooser", lambda chooser: None)
    page.goto(plan["base"] + plan["url"], wait_until="domcontentloaded")
    check_login(page)
    if page_key(page.url) != page_key(plan["url"]):
        raise StepFailed("wrong_page", "the site opened a different page", url_path=urlsplit(page.url).path)
    state = {"matched": {}}
    for step in plan["steps"]:
        run_step(page, step, plan, state)
    check_login(page)
    button, state["matched"]["final"] = final_button(page, plan)
    wrong = mismatches(page, plan)
    if wrong:
        raise StepFailed("values_differ", "the page does not show the approved values", fields=wrong)
    if plan["final"].get("needs_dialog"):
        confirm_dialog(page).evaluate("(e, [a, v]) => e.setAttribute(a, v)", [DIALOG_STAMP_ATTRIBUTE, plan["stamp"]])
    page.evaluate("([a, v]) => document.body.setAttribute(a, v)", [STAMP_ATTRIBUTE, plan["stamp"]])
    return {"ok": True, "matched": state["matched"], "checked": kept_fields(plan), "switches": state.get("switches", {}),
            "is_button_enabled": button.is_enabled(), "url_path": urlsplit(page.url).path,
            "screenshot": screenshot(page, plan)}


def submit(page, plan: dict) -> dict:
    """One press of the final button. `pressed` tells the caller whether anything may have been sent"""
    check_login(page)
    stamp = page.evaluate("(a) => document.body.getAttribute(a)", STAMP_ATTRIBUTE)
    if stamp != plan["stamp"] or page_key(page.url) != page_key(plan["filled_path"]):
        raise StepFailed("page_changed", "the window no longer holds this draft; nothing was pressed")
    wrong = mismatches(page, plan)
    if wrong:
        raise StepFailed("values_differ", "the page changed since fill; nothing was pressed", fields=wrong)
    if plan["final"].get("needs_dialog"):
        dialog = top_dialog(page)
        if dialog is None or dialog.get_attribute(DIALOG_STAMP_ATTRIBUTE) != plan["stamp"]:
            raise StepFailed("page_changed", "the confirmation window of this draft is gone; nothing was pressed")
    kind = plan["success"]["kind"]
    before = listed_count(page, plan) if kind in ("listed", "unlisted") else evidence_count(page, plan) if kind == "new_text" else 0
    button, _ = final_button(page, plan)
    if not button.is_enabled():
        raise StepFailed("button_disabled", "the send button is disabled; nothing was pressed")
    page.evaluate("(a) => document.body.removeAttribute(a)", STAMP_ATTRIBUTE)
    try:
        button.click()
        confirmed = wait_for_confirmation(page, plan, before)
        picture = {"picture": picture_state(page, plan)} if confirmed and plan.get("image") \
            and plan["success"]["kind"] in ("listed", "new_text") else {}
        return {"ok": True, "pressed": True, "confirmed": confirmed, **picture, "url_path": urlsplit(page.url).path,
                "screenshot": screenshot(page, plan)}
    except Exception as error:
        return {"ok": True, "pressed": True, "confirmed": False, "reason": type(error).__name__}


def read(page, plan: dict) -> dict:
    """The user's own entries or the comments of one post"""
    if plan["kind"] in ACCOUNT_READS:
        if plan["kind"] == "photo-current":  # every other account read opens its page itself (one load, not two)
            page.goto(plan["base"] + plan["url"], wait_until="domcontentloaded")
        return ACCOUNT_READS[plan["kind"]](page, plan)
    page.goto(plan["base"] + plan["url"], wait_until="domcontentloaded")
    check_login(page)
    page.wait_for_timeout(1500)
    if plan["kind"] == "comments":
        return {"ok": True, "comments": [text[:300] for text in read_comments(page, plan["selectors"])[:30]]}
    scroll_to_end(page)
    rows = page.evaluate("""() => {
      const rows = {};
      const idOf = link => (link.getAttribute('href').match(/forms\\/(\\d+)/) || [])[1];
      for (const link of document.querySelectorAll('a[href*="/edit/forms/"]')) {
        const id = idOf(link);
        if (!id) continue;
        // The row is the largest box around the link that holds no other entry
        let item = link;
        while (item.parentElement && item.parentElement !== document.body
               && [...item.parentElement.querySelectorAll('a[href*="/edit/forms/"]')].every(a => !idOf(a) || idOf(a) === id)
               && item.parentElement.querySelectorAll('h1, h2').length === 0) {
          item = item.parentElement;
        }
        rows[id] = item.innerText.replace(/\\s*\\n\\s*/g, ' | ').trim().slice(0, 300);
      }
      return Object.entries(rows).map(([id, text]) => ({id, text}));
    }""")
    return {"ok": True, "entries": rows}


def status(page, plan: dict) -> dict:
    path = urlsplit(page.url).path
    on_site = page.url.startswith(plan["base"])
    return {"ok": True, "url_path": path, "is_on_site": on_site,
            "is_logged_in": on_site and path != "/" and not any(path.startswith(p) for p in LOGIN_PATHS)}


def run(page, plan: dict) -> dict:
    try:
        if plan["mode"] == "fill" and "expected_account" in plan:  # every write starts here (also the dry run)
            refusal = member_refusal(page, plan)
            if refusal:
                return refusal
        modes = {"fill": fill, "submit": submit, "read": read, "status": status, "collect": globals().get("collect"),
                 "probe": globals().get("probe")}
        if plan["mode"] == "member":  # who is signed in; the caller compares and never prints it
            member = signed_in_member(page, plan["base"])
            check_protection(page)
            return {"ok": True, "member": member}
        return modes[plan["mode"]](page, plan)
    except StepFailed as failure:
        return {"ok": False, "code": failure.code, "error": str(failure), "pressed": False, **failure.details}

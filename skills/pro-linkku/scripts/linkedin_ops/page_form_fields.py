"""Any LinkedIn form as a list of fields, and one value put into one field.
browser.py appends this file to page_engine.py. No label is expected here: what the form calls a field is material for the agent"""

SWITCH_CLICK_TIMEOUT_MILLISECONDS = 2000  # 가려진 단추 누르기 상한
SUGGESTION_KEY_DELAY_MILLISECONDS = 10  # 추천 칸 글자 간격
TEXT_KEY_DELAY_MILLISECONDS = 20  # 본문 글자 간격
FILE_ATTACH_SETTLE_MILLISECONDS = 2000  # 파일을 붙인 뒤
FIELD_SETTLE_WAIT_SECONDS = 1  # 칸 값·추천 목록이 바뀌는 상한
FORM_FIELD_ATTRIBUTE = "data-pl-form-field"
FORM_CONTROLS = ("input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=image]):not([type=reset])"
                 ":not([type=password]), textarea, select, [contenteditable=true], [contenteditable=''], [role=textbox], "
                 "[role=combobox], [role=checkbox], [role=switch], [role=radio], button[aria-haspopup=listbox]")
FORM_OPTIONS_SHOWN = 40  # 선택지가 더 많으면 앞부분과 개수만 (연도 목록)
FORM_SUGGESTIONS_SHOWN = 10
FORM_SUGGESTION_WAIT_SECONDS = 5
# 인맥 알림 스위치: 사람이 켜 달라고 하지 않으면 항상 끔
FORM_NOTIFY_WORDS = re.compile(r"notify|share (this|these|it|with|your|profile)|your network|인맥|네트워크에|알리", re.IGNORECASE)
FORM_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")

# Locators reach into open shadow roots, so every lookup starts from the element's own root
FORM_SCAN_SCRIPT = """(elements, [attribute, optionsShown]) => {
  const clean = text => (text || '').replace(/\\s+/g, ' ').trim();
  const once = text => {  // a label written twice: once for the eye, once for a screen reader
    const half = text.slice(0, Math.floor(text.length / 2)).trim();
    return half && clean(half + ' ' + half) === text || half && half + half === text ? half : text;
  };
  const controls = 'input,textarea,select,option,script,style,[contenteditable=true],[role=textbox],[role=listbox],[role=switch]';
  const textOf = node => {
    if (!node) return '';
    const copy = node.cloneNode(true);
    copy.querySelectorAll(controls).forEach(n => n.remove());
    return once(clean(copy.textContent));
  };
  const up = node => node.parentElement || (node.getRootNode().host || null);
  const isShown = node => node.getClientRects().length > 0 && getComputedStyle(node).visibility !== 'hidden';
  const named = (element, name) => clean((element.getAttribute(name) || '').split(/\\s+/).filter(Boolean)
    .map(id => textOf(element.getRootNode().querySelector('#' + CSS.escape(id)))).join(' '));
  const rows = [];
  for (const e of elements) {
    const tag = e.tagName, type = (e.getAttribute('type') || '').toLowerCase(), role = e.getAttribute('role') || '';
    const isInput = ['INPUT', 'TEXTAREA', 'SELECT'].includes(tag);
    if (!isInput && elements.some(other => other !== e && e.contains(other))) continue;  // a box around the real control
    if (elements.some(other => other !== e && other.isContentEditable && other.contains(e))) continue;
    if (e.closest('footer') && !e.closest('[role=dialog],dialog')) continue;  // the page's own language box
    if (e.closest('.msg-overlay-container,[role=search],header nav,[role=listbox]')) continue;
    const labels = [...(e.labels || [])], wrap = e.closest('label');
    const isFile = type === 'file';
    if (!isFile && !isShown(e) && !labels.some(isShown) && !(wrap && isShown(wrap))) continue;
    const isChecked = type === 'checkbox' || type === 'radio' || ['checkbox', 'switch', 'radio'].includes(role);
    let kind = 'text';
    if (isFile) kind = 'file';
    else if (type === 'radio' || role === 'radio') kind = 'radio';
    else if (isChecked) kind = role === 'switch' ? 'switch' : 'checkbox';
    else if (tag === 'SELECT') kind = 'select';
    else if (tag === 'BUTTON' || role === 'combobox' && !isInput && !e.isContentEditable) kind = 'menu';
    else if (role === 'combobox' || e.hasAttribute('list') || ['list', 'both'].includes(e.getAttribute('aria-autocomplete'))
             || e.getAttribute('aria-haspopup') === 'listbox') kind = 'suggest';
    else if (tag === 'TEXTAREA' || !isInput) kind = 'long_text';
    const placeholder = clean(e.getAttribute('placeholder') || e.getAttribute('aria-placeholder') || e.getAttribute('data-placeholder'));
    let label = named(e, 'aria-labelledby') || clean(e.getAttribute('aria-label')) || textOf(labels[0] || wrap) || clean(e.getAttribute('title'));
    const set = e.closest('fieldset'), around = e.closest('[role=group],[role=radiogroup]');
    let group = set ? textOf(set.querySelector('legend')) : '';
    if (!group && around) group = named(around, 'aria-labelledby') || clean(around.getAttribute('aria-label'));
    const plainLabel = label.replace(/\\s*\\*\\s*$/, '');
    let nearby = '';
    for (let box = up(e), level = 0; box && level < 6 && !nearby; box = up(box), level++) {
      const text = textOf(box);
      if (text.replace(/\\s*\\*\\s*/, '') !== plainLabel) nearby = text.slice(0, 160);
    }
    const described = named(e, 'aria-describedby');
    const counter = (described + ' ' + nearby).match(/\\d[\\d,]*\\s*\\/\\s*(\\d[\\d,]*)/);
    const words = (label + ' ' + placeholder + ' ' + described).match(/최대\\s*([\\d,]+)\\s*자|max(?:imum)?\\D{0,12}([\\d,]+)|([\\d,]+)\\s*characters/i);
    const limit = e.maxLength > 0 ? e.maxLength : Number(((counter && counter[1]) || (words && (words[1] || words[2] || words[3])) || '').replace(/,/g, '')) || null;
    let value;
    if (isFile) value = [...e.files].map(file => file.name).join(', ');
    else if (isChecked) value = isInput ? e.checked : e.getAttribute('aria-checked') === 'true';
    else if (tag === 'SELECT') value = e.value ? clean((e.selectedOptions[0] || {}).text) : '';
    else if (tag === 'BUTTON' || kind === 'menu') value = clean(e.innerText);
    else value = isInput ? e.value : e.innerText.replace(/\\u00a0/g, ' ').trimEnd();
    if (!e.getAttribute(attribute)) { window.plFormFields = (window.plFormFields || 0) + 1; e.setAttribute(attribute, 'f' + window.plFormFields); }
    const row = {id: e.getAttribute(attribute), label: plainLabel || placeholder || nearby.slice(0, 80), kind, value};
    if (group) row.group = group.replace(/\\s*\\*\\s*$/, '');
    if (placeholder && placeholder !== row.label) row.placeholder = placeholder;
    if (nearby && nearby !== row.label) row.nearby = nearby;
    if (e.required || e.getAttribute('aria-required') === 'true' || /\\*\\s*$/.test(label) || /\\*\\s*$/.test(group)) row.required = true;
    if (limit) row.limit = limit;
    if (e.disabled || e.getAttribute('aria-disabled') === 'true') row.is_disabled = true;
    if (isFile && e.accept) row.accept = e.accept;
    if (tag === 'SELECT') {
      const options = [...e.options].filter(o => o.value).map(o => clean(o.text));
      row.options = options.slice(0, optionsShown);
      if (options.length > optionsShown) { row.options_count = options.length; row.last_option = options[options.length - 1]; }
    }
    if (e.getAttribute('aria-invalid') === 'true') row.error = named(e, 'aria-errormessage') || described || 'marked as wrong by the page';
    rows.push(row);
  }
  return rows;
}"""
FORM_SELECT_OPTIONS_SCRIPT = "(e) => [...e.options].map(o => [o.value, o.text.trim()])"


def form_fields(page) -> list[dict]:
    """Fields of the topmost window (else of the page), each with a lasting `key` for comparing across calls"""
    place = scope_of(page)
    rows = place.locator(FORM_CONTROLS).evaluate_all(FORM_SCAN_SCRIPT, [FORM_FIELD_ATTRIBUTE, FORM_OPTIONS_SHOWN])
    seen: dict[str, int] = {}
    for row in rows:
        name = " | ".join([row.get("group", ""), row["label"], row["kind"]])
        seen[name] = seen.get(name, 0) + 1
        row["key"] = f"{name} | {seen[name]}"
        if row["kind"] in ("checkbox", "switch") and FORM_NOTIFY_WORDS.search(" ".join([row["label"], row.get("group", "")])):
            row["is_network_notice"] = True
    return rows


def form_field_named(fields: list[dict], name: str) -> list[dict]:
    """Fields the agent means: id, saved key, label, or "group > label" """
    for pick in (lambda f: f["id"] == name, lambda f: f["key"] == name,
                 lambda f: f"{f.get('group', '')} > {f['label']}".casefold() == name.casefold(),
                 lambda f: f["label"].casefold() == name.casefold()):
        found = [field for field in fields if pick(field)]
        if found:
            return found
    return []


def form_element(page, field: dict):
    return page.locator(f"[{FORM_FIELD_ATTRIBUTE}='{field['id']}']").first


def form_press_control(element) -> None:
    """Switches are often drawn over a hidden input: press it like a person, else through the page"""
    try:
        element.click(timeout=SWITCH_CLICK_TIMEOUT_MILLISECONDS)
    except Exception:
        element.evaluate("e => ((e.labels && e.labels[0]) || e).click()")


def form_set_checked(page, field: dict, wanted: bool) -> None:
    element = form_element(page, field)
    read = "e => e.tagName === 'INPUT' ? e.checked : e.getAttribute('aria-checked') === 'true'"
    for press in (lambda: form_press_control(element), lambda: element.evaluate("e => e.click()")):
        if element.evaluate(read) == wanted:
            return
        press()
        form_until(page, lambda: element.evaluate(read) == wanted, FIELD_SETTLE_WAIT_SECONDS)


def form_month_number(text: str) -> int | None:
    """"5", "05", "May", "5월" > 5"""
    word = text.strip().casefold()
    digits = re.fullmatch(r"0?(\d{1,2})\s*월?", word)
    if digits and 1 <= int(digits.group(1)) <= 12:
        return int(digits.group(1))
    return next((n for n, name in enumerate(FORM_MONTHS, 1) if len(word) >= 3 and name.startswith(word.rstrip("."))), None)


def form_pick_option(options: list[str], wanted: str) -> int | None:
    """Index of the meant option: same text, same month, else the only one that contains the words"""
    plain = [normalize(option).casefold() for option in options]
    word = normalize(wanted).casefold()
    if word in plain:
        return plain.index(word)
    first_lines = [option.split("|")[0].strip() for option in plain]
    if first_lines.count(word) == 1:
        return first_lines.index(word)
    month = form_month_number(wanted)
    if month and sum(form_month_number(option) is not None for option in options) >= 12:
        return next((n for n, option in enumerate(options) if form_month_number(option) == month), None)
    containing = [n for n, option in enumerate(plain) if word and word in option]
    return containing[0] if len(containing) == 1 else None


def form_select(page, field: dict, wanted: str) -> dict:
    element = form_element(page, field)
    options = element.evaluate(FORM_SELECT_OPTIONS_SCRIPT)
    chosen = next((value for value, _ in options if value == wanted), None) if wanted else next((v for v, _ in options if not v), "")
    if chosen is None:
        index = form_pick_option([text for _, text in options], wanted)
        if index is None:
            return {"problem": "not_offered", "offered": [text for value, text in options if value][:FORM_OPTIONS_SHOWN]}
        chosen = options[index][0]
    element.select_option(chosen)
    return {}


def form_suggestions(page) -> list:
    """Visible rows of the open suggestion list"""
    return visible(page.locator("[role=option]:not(select *), [role=listbox] li:not([role])"))


def form_wait_suggestions(page) -> list:
    """Wait until the list is there and no longer changes (the first rows arrive before the rest)"""
    deadline, before = time.time() + FORM_SUGGESTION_WAIT_SECONDS, None
    while time.time() < deadline:
        page.wait_for_timeout(FORM_LOOK_MILLISECONDS)
        texts = [row.inner_text() for row in form_suggestions(page)]
        if texts and texts == before:
            break
        before = texts
    return form_suggestions(page)


def form_choose(page, field: dict, wanted: dict) -> dict:
    """Type-ahead or menu: type, then press the suggestion the agent picked; without a pick the list goes back to the agent"""
    element = form_element(page, field)
    if field["kind"] == "menu":
        element.click()
    else:
        element.click()
        element.fill("")
        element.press_sequentially(wanted["text"], delay=SUGGESTION_KEY_DELAY_MILLISECONDS)
    rows = form_wait_suggestions(page) if wanted["text"] or field["kind"] == "menu" else []
    texts = [re.sub(r"\s*\n\s*", " | ", row.inner_text().strip()) for row in rows]
    pick = wanted.get("pick")
    if isinstance(pick, int) and not isinstance(pick, bool):
        index = pick - 1 if 1 <= pick <= len(texts) else None
    elif pick or field["kind"] == "menu":
        index = form_pick_option(texts, str(pick or wanted["text"]))
    else:  # 고르지 않았어도 글자가 똑같은 제안이 하나면 그것
        same = [n for n, text in enumerate(texts) if text.split("|")[0].strip().casefold() == wanted["text"].strip().casefold()]
        index = same[0] if len(same) == 1 else None
    if index is not None:
        form_press_control(rows[index])
        form_until(page, lambda: not form_suggestions(page), FIELD_SETTLE_WAIT_SECONDS)
        return {"picked": texts[index]}
    element.evaluate("e => e.blur()")
    if field["kind"] == "menu" and rows:
        element.click()  # (목록 닫기)
    shown = texts[:FORM_SUGGESTIONS_SHOWN]
    if pick or field["kind"] == "menu":
        return {"problem": "not_offered", "suggestions": shown}
    return {"suggestions": shown} if shown else {}


def form_type(page, field: dict, wanted: str) -> None:
    element = form_element(page, field)
    element.fill(wanted)
    element.evaluate("e => e.blur()")
    if normalize(read_value(element)) != normalize(wanted):  # 글자마다 형식을 맞추는 칸
        element.click()
        element.press("ControlOrMeta+a")
        element.press_sequentially(wanted, delay=TEXT_KEY_DELAY_MILLISECONDS)
        element.evaluate("e => e.blur()")


def form_set(page, field: dict, wanted) -> dict:
    """One value into one field. wanted: text, true or false, {"text", "pick"}, or a file path for a file field"""
    if field.get("is_disabled"):
        return {"problem": "disabled"}
    if field["kind"] in ("checkbox", "switch", "radio"):
        if not isinstance(wanted, bool):
            return {"problem": "needs_true_or_false"}
        form_set_checked(page, field, wanted)
        return {}
    if field["kind"] == "file":
        form_element(page, field).set_input_files(str(wanted))
        page.wait_for_timeout(FILE_ATTACH_SETTLE_MILLISECONDS)
        return {}
    if field["kind"] in ("suggest", "menu"):
        return form_choose(page, field, wanted if isinstance(wanted, dict) else {"text": str(wanted)})
    text = str(wanted["text"]) if isinstance(wanted, dict) else str(wanted)
    if field["kind"] == "select":
        return form_select(page, field, text)
    form_type(page, field, text)
    return {"problem": "longer_than_the_limit"} if field.get("limit") and len(text) > field["limit"] else {}

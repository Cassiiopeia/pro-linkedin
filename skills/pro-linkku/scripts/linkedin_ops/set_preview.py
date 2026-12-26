"""featured preview: card pictures > one picture of everything as a visitor sees it > set-plan.json
`--change N` redoes one card only; the other cards keep their pictures"""
from __future__ import annotations

import html
import json
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path

from linkedin_ops.input_text import read_input
from linkedin_ops import banner, card_pictures, set_plan, store

PAGE_WIDTH = 900
DRAFT_FILE = "set-preview.json"
TITLE_LIMIT, DESCRIPTION_LIMIT = 200, 400
VISIBLE_TITLE_WIDTH = 27  # 프로필 화면의 카드에 보이는 제목 폭 (넓은 라틴 글자 수; 추천 목록에서는 약 39)
NARROW_CHARACTERS = "iIjlt.,:;'|! ()[]"


def visible_title(title: str) -> str:
    """LinkedIn 처럼 자른 제목 (한글·한자 1.7, 좁은 글자 0.5)"""
    width = 0.0
    for index, letter in enumerate(title):
        width += 1.7 if unicodedata.east_asian_width(letter) in "WF" else 0.5 if letter in NARROW_CHARACTERS else 1
        if width > VISIBLE_TITLE_WIDTH:
            return title[:index].rstrip() + "…"
    return title


def hidden_names(cards: list[dict]) -> list[dict]:
    """잘려서 제품 이름이 안 보이는 제목"""
    found = []
    for number, card in enumerate(cards, 1):
        name, shown = card_pictures.product_name(card, card.get("page_name", "")), visible_title(card["title"])
        if shown != card["title"] and name not in shown:
            found.append({"card": number, "name": name, "visible": shown,
                          "hint": "shorten the slogan so the product name is inside the visible part"})
    return found


def _folder() -> Path:
    return store.work_folder() / "set-preview"


def _before() -> dict:
    """프로필에서 읽어 둔 현재 헤드라인과 소개"""
    saved = store.read_json(store.work_folder() / "recommend.json", {})
    return {**saved.get("texts", {}), **{i["section"]: i["before"] for i in saved.get("items", []) if i["section"] in ("headline", "about") and i["before"]}}


def problems(spec: dict) -> list[str]:
    found = []
    for number, card in enumerate(spec.get("cards", []), 1):
        if not card.get("title"):
            found.append(f"card {number}: title is missing")
        if len(card.get("title", "")) > TITLE_LIMIT or len(card.get("description", "")) > DESCRIPTION_LIMIT:
            found.append(f"card {number}: title or description is too long")
        if card.get("picture") and not Path(card["picture"]).expanduser().is_file():
            found.append(f"card {number}: picture file not found")
    banner_image = (spec.get("banner") or {}).get("image")
    if banner_image and not Path(banner_image).expanduser().is_file():
        found.append("banner: picture file not found")
    if not any(spec.get(key) for key in ("banner", "headline", "about", "cards", "entries")):
        found.append("nothing to show")
    return found


def entries_of(spec: dict, before: dict) -> list[dict]:
    """입력 > 넣는 순서의 항목"""
    entries = []
    if spec.get("banner"):
        entries.append({"section": "banner", "action": "banner", "values": {"image": str(Path(spec["banner"]["image"]).expanduser().resolve())}})
    for section in ("headline", "about"):
        if spec.get(section):
            entries.append({"section": section, "action": f"{section}-edit", "values": {section: spec[section]},
                            **({"before": {section: before[section]}} if section in before else {})})
    entries += [{"section": "featured", "action": "featured-add",
                 "values": {"url": c.get("link", ""), "title": c["title"], "description": c.get("description", ""), "image": c["picture"]}}
                for c in spec.get("cards", [])]
    return entries + spec.get("entries", [])


def page_html(entries: list[dict]) -> str:
    """방문자가 보는 모양: 배너, 헤드라인, 소개, 추천 칸 카드 줄, 나머지 항목"""
    text = lambda value: html.escape(str(value)).replace("\n", "<br>")
    blocks, cards, others = [], [], []
    for entry in entries:
        values, before = entry["values"], entry.get("before") or {}
        if entry["section"] == "banner":
            blocks.append(f'<img class="banner" src="{banner.image_data_uri(values["image"])}">')
        elif entry["section"] in ("headline", "about"):
            name = entry["section"]
            label = "헤드라인 (이름 아래 한 줄)" if name == "headline" else "소개 (프로필 중간의 긴 글)"
            old = f'<p class="old">지금: {text(before[name])}</p>' if before.get(name) else ""
            blocks.append(f'<section><h2>{label}</h2>{old}<p>{text(values[name])}</p></section>')
        elif entry["section"] == "featured":
            number = len(cards) + 1
            cards.append(f'<div class="card"><img src="{banner.image_data_uri(values["image"])}"><b class="title">{text(visible_title(values["title"]))}</b>'
                         f'<span class="description">{text(values["description"])}</span><small>{number}. {text(values["url"])}</small>'
                         + (f'<span class="whole">전체 제목: {text(values["title"])}</span>' if visible_title(values["title"]) != values["title"] else "")
                         + '<span class="whole more"></span></div>')
        else:
            others.append(f'<li>{text(entry["section"])}: {text(", ".join(str(v) for v in values.values()))}</li>')
    if cards:
        blocks.append(f'<section><h2>추천 칸 (왼쪽부터 이 순서)</h2><div class="row">{"".join(cards)}</div></section>')
    if others:
        blocks.append(f'<section><ul>{"".join(others)}</ul></section>')
    return f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;width:{PAGE_WIDTH}px;background:#f4f2ee;font:15px/1.5 'Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#1d1d1d}}
.banner{{width:100%;display:block}} section{{background:#fff;margin:12px 0;padding:16px 20px}} h2{{font-size:17px;margin:0 0 8px}}
.old{{color:#777}} .row{{display:flex;flex-wrap:wrap;gap:14px}} .card{{width:272px;border:1px solid #ddd;border-radius:8px;overflow:hidden;display:flex;flex-direction:column}}
.card img{{width:272px;height:142px;object-fit:cover}} .card b,.card span,.card small{{margin:4px 10px}}
.title{{white-space:nowrap;overflow:hidden}} .description{{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.description,small{{color:#666;font-size:13px}} small{{overflow-wrap:anywhere}} .whole{{font-size:12px;color:#888}}
</style>{''.join(blocks)}<pre id="measure" hidden></pre><script>
// 잘려 보이는 제목이나 설명은 전체 글을 아래에 함께 보여 줌 (yes 는 보인 것에만)
for (const card of document.querySelectorAll('.card')) {{
  const cut = [...card.querySelectorAll('.description')].filter(e => e.scrollHeight > e.clientHeight + 1);
  card.querySelector('.more').textContent = cut.length ? '전체: ' + cut.map(e => e.textContent).join(' / ') : '';
}}
document.getElementById('measure').textContent = JSON.stringify({{height: document.body.scrollHeight}});
</script>"""


def render(entries: list[dict], target: Path) -> None:
    work = Path(tempfile.mkdtemp(prefix="pro-linkku-set-"))
    try:
        source = work / "set.html"
        source.write_text(page_html(entries), encoding="utf-8")
        height = banner.measure(source, work / "profile")["height"]
        banner.chrome_run([f"--window-size={PAGE_WIDTH},{height}", f"--virtual-time-budget={banner.MEASURE_BUDGET_MILLISECONDS}",
                           f"--screenshot={target}", source.as_uri()], work / "profile")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def preview(spec: dict, language: str, changed: int | None = None) -> dict:
    """카드 그림 (바꾼 카드만 다시) > 전체 그림 > 계획 파일"""
    found = problems(spec)
    if found:
        return {"ok": False, "code": "bad_plan", "problems": found, "summary": "; ".join(found), "next": "fix the input"}
    account = store.settings().get("expected_account")
    if not account:
        return {"ok": False, "code": "account_not_saved", "error": "no LinkedIn account is saved", "next": "profile read"}
    notes = []
    for number, card in enumerate(spec.get("cards", []), 1):
        if not card.get("made") or number == changed:
            made = card_pictures.card_picture({**card, "picture": card.get("chosen")or card.get("picture")}, language, _folder())
            card.update(chosen=card.get("chosen") or card.get("picture"), picture=made["picture"], made=made["made"], page_name=made["page_name"])
            notes.append({"card": number, "title": card["title"], "page_name": made["page_name"], "made": made["made"], "dropped": made["dropped"]})
    entries = entries_of(spec, _before())
    _folder().mkdir(parents=True, exist_ok=True)
    shown = _folder() / "preview.png"
    render(entries, shown)
    plan = set_plan.write(account, entries)
    store.write_json(_folder() / DRAFT_FILE, spec)
    return {"ok": True, "picture": str(shown), "plan": str(set_plan.path()), "confirm_code": plan["code"], "cards": notes, "hidden_names": hidden_names(spec.get("cards", [])),
            "summary": f"{len(entries)} items shown in one picture; nothing was entered",
            "next": f"show the picture; shorten each title in hidden_names; fix any title that differs from page_name; after one yes: profile set --confirm {plan['code']}; "
                    "another picture for one card: featured preview --change N [--picture FILE]"}


def command(args) -> dict:
    """featured preview --input SET.json | --change N [--picture FILE]"""
    try:
        from PIL import Image  # noqa: F401 — setup 이 설치
    except ImportError:
        return {"ok": False, "code": "setup_needed", "error": "Pillow is not installed for pro-linkku", "next": "setup"}
    if args.change:
        spec = store.read_json(_folder() / DRAFT_FILE, None)
        if not spec or not 1 <= args.change <= len(spec.get("cards", [])):
            return {"ok": False, "code": "bad_args", "error": "no such card in the last preview", "next": "featured preview --input FILE"}
        if args.picture:
            spec["cards"][args.change - 1]["chosen"] = str(Path(args.picture).expanduser().resolve())
    else:
        spec = json.loads(read_input(args.input))
    return preview(spec, args.lang, args.change)

"""One Korean preview page: the post with its card as LinkedIn shows it, the profile entry with Korean field names,
what "예" will do and how to undo it. No internal keys; refused when the post fails `brag check`"""
import base64
import json
import shutil
import tempfile
from pathlib import Path

from linkedin_ops import banner, brag, brag_card, store

PREVIEW_WIDTH = 760
DEFAULT_PERSON_NAME = "(내 이름)"
# 공개 범위·댓글 설정값 > 화면 표시
AUDIENCE_LABELS_KO = {"anyone": "누구나", "connections": "1촌", "off": "끔"}
# 도구에 삭제 동작이 없는 항목 (사용자가 직접 지움)
SECTIONS_WITHOUT_DELETE = {"featured"}


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace("\n", "<br>")


def _section_html(entry: dict, types: dict) -> str:
    rows = "".join(f"<div class='row'><span>{_escape(types['field_labels_ko'].get(field, field))}</span><b>{_escape(brag.format_date_ko(value) if field.endswith('date') else value)}</b></div>"
                   for field, value in entry["fields"].items())
    return (f"<div class='card'><h3>프로필에 추가될 항목: {_escape(types['section_labels_ko'][entry['section']])}</h3>{rows}</div>")


def _consequence_html(entry: dict | None, types: dict) -> str:
    steps = ["위 글을 올립니다."] + ([f"프로필 '{types['section_labels_ko'][entry['section']]}'에 위 항목을 추가합니다."] if entry else []) + ["올라간 것을 다시 읽어 확인해 알려드립니다."]
    undo = ["올린 글은 삭제할 수 있습니다."]
    if entry and entry["section"] in SECTIONS_WITHOUT_DELETE:
        undo.append(f"'{types['section_labels_ko'][entry['section']]}' 항목은 도구로 지울 수 없어 손으로 지우셔야 합니다.")
    elif entry:
        undo.append("추가한 항목은 다시 제거할 수 있습니다.")
    settings = store.settings()
    audience = (f"<p class='no'>공개 범위: {AUDIENCE_LABELS_KO[settings['post_visibility']]}, "
                f"댓글: {AUDIENCE_LABELS_KO[settings['post_comments']]}</p>")
    items = lambda lines: "".join(f"<li>{_escape(line)}</li>" for line in lines)
    return (f"<div class='card plain'>{audience}<h3>'예'를 누르면</h3><ol>{items(steps)}</ol><h3>되돌리려면</h3><ul>{items(undo)}</ul>"
            "<p class='no'>'아니오'를 누르면 아무것도 올라가지 않습니다.</p></div>")


def _html(plan_input: dict, card_png: str | None, types: dict) -> str:
    # 글만 올리는 요청이면 프로필 항목 제외
    entry = None if plan_input.get("is_post_only") else brag.section_entry(types["types"][plan_input["type"]], brag.clean_facts(plan_input.get("facts", {})))
    person = plan_input.get("person", {})
    photo = f"<img class='avatar' src='{banner.image_data_uri(person['photo'])}'>" if person.get("photo") else "<div class='avatar'></div>"
    card = f"<img class='postcard' src='data:image/png;base64,{base64.b64encode(Path(card_png).read_bytes()).decode()}'>" if card_png else ""
    return f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;padding:24px;width:{PREVIEW_WIDTH - 48}px;background:#f3f2ef;font:15px/1.5 'Apple SD Gothic Neo','Noto Sans KR','Malgun Gothic',Arial,sans-serif;color:#000}}
.card{{background:#fff;border:1px solid #e0dfdc;border-radius:8px;padding:16px;margin-bottom:12px}}
.plain{{background:#fff}} h3{{margin:0 0 8px;font-size:16px}} .who{{display:flex;gap:10px;align-items:center;margin-bottom:10px}}
.avatar{{width:48px;height:48px;border-radius:50%;background:#d0d4d8;object-fit:cover}} .who b{{display:block}} .who span{{color:rgba(0,0,0,.6);font-size:12px}}
.text{{margin-bottom:10px;word-break:keep-all}} .postcard{{width:100%;display:block;border-radius:4px}}
.row{{display:flex;gap:12px;padding:6px 0;border-top:1px solid #eee}} .row span{{width:80px;color:rgba(0,0,0,.6);flex:none}}
ol,ul{{margin:0 0 10px;padding-left:20px}} .no{{margin:0;color:rgba(0,0,0,.6)}}
</style><div class="card"><div class="who">{photo}<div><b>{_escape(person.get('name', DEFAULT_PERSON_NAME))}</b><span>방금</span></div></div>
<div class="text">{_escape(plan_input['text'])}</div>{card}</div>
{_section_html(entry, types) if entry else ''}{_consequence_html(entry, types)}
<pre id="measure" hidden></pre><script>document.fonts.ready.then(()=>{{document.getElementById("measure").textContent=JSON.stringify({{height:document.body.scrollHeight+24}})}})</script>"""


def build_preview(plan_input: dict, out_path: str | None) -> dict:
    """post + card + section entry > one Korean page (HTML, and PNG next to it); refused if the post fails the check"""
    types = brag.load_types()
    refused = None if plan_input.get("is_post_only") else brag.unknown_type(plan_input.get("type"), types)
    if refused:
        return refused
    verdict = brag.check_text(plan_input.get("text", ""), brag.clean_facts(plan_input.get("facts", {})), plan_input.get("language", "ko"), str(plan_input.get("said", "")), plan_input.get("is_wish_public") is True,
                              plan_input.get("inside_numbers"), plan_input.get("is_numbers_public") is True)
    if not verdict["ok"]:
        return {**verdict, "summary": "no preview: " + verdict["summary"]}
    work = Path(tempfile.mkdtemp(prefix="pro-linkku-preview-"))
    try:
        card_png = None
        if plan_input.get("card"):
            rendered = brag_card.render_card(plan_input["card"], str(work / "card.png"))
            if not rendered["ok"]:
                return {**rendered, "summary": "no preview: " + rendered["summary"]}
            card_png = rendered["png"]
        html_path = work / "preview.html"
        html_path.write_text(_html(plan_input, card_png, types), encoding="utf-8")
        height = banner.measure(html_path, work / "profile")["height"]
        result = {"ok": True, "code": "ok", "summary": "preview page built", "next": "show it to the user and ask for one yes"}
        if out_path:
            target = Path(out_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(html_path, target.with_suffix(".html"))
            banner.chrome_run([f"--window-size={PREVIEW_WIDTH},{int(height)}", f"--virtual-time-budget={banner.MEASURE_BUDGET_MILLISECONDS}",
                               f"--screenshot={target.with_suffix('.png')}", html_path.as_uri()], work / "profile")
            result.update(html=str(target.with_suffix(".html")), png=str(target.with_suffix(".png")), summary=f"preview written: {target.with_suffix('.png')}")
        return result
    finally:
        shutil.rmtree(work, ignore_errors=True)

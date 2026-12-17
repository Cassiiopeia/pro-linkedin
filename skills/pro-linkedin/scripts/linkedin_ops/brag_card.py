"""Post card 1200x627: type chip, large result line, project, date, photo or screenshot, on the same ground as the banner
Own headless Chrome with a temp profile (never the signed-in browser); text is measured, not guessed"""
import json
import shutil
import tempfile
from pathlib import Path

from linkedin_ops import banner, brag, natural

RULES_FILE = Path(__file__).with_name("brag_card.json")


def load_rules() -> dict:
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;")


def layout_for(card: dict, rules: dict) -> dict:
    """그림이 없는 카드: 글이 카드 전체를 채우는 배치"""
    return rules if card.get("image") else {**rules, **rules["text_only"]}


def card_html(card: dict, rules: dict) -> str:
    column, box = rules["text_column"], rules["image_box"]
    ground = banner.image_data_uri(card["ground"]) if card.get("ground") else ""
    image = banner.image_data_uri(card["image"]) if card.get("image") else ""
    config = json.dumps({"rules": rules, "tone": card.get("tone", "auto"), "ground": ground})
    date = brag.format_date_ko(card.get("date", "")) if card.get("language", "ko") == "ko" else card.get("date", "")
    meta = "".join(f'<div class="{cls}">{_escape(value)}</div>' for value, cls in ((card.get("project", ""), "project"), (date, "date")) if value)
    return f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;width:{rules['width']}px;height:{rules['height']}px;overflow:hidden}}
#card{{position:relative;width:{rules['width']}px;height:{rules['height']}px;background:#eef1f4 url({ground!r}) center/cover no-repeat;font-family:{rules['font_family']};color:#111;overflow:hidden}}
#scrim{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(255,255,255,.94) 0,rgba(255,255,255,.9) 52%,rgba(255,255,255,.5) 62%,rgba(255,255,255,0) 72%)}}
#card.light #scrim{{background:linear-gradient(90deg,rgba(8,14,40,.92) 0,rgba(8,14,40,.88) 52%,rgba(8,14,40,.5) 62%,rgba(8,14,40,0) 72%)}}
#card.light{{color:#fff}}
#column{{position:absolute;left:{column['x']}px;top:{column['y']}px;width:{column['width']}px;height:{column['height']}px;display:flex;flex-direction:column;justify-content:center;gap:20px}}
#card.text-only #scrim{{display:none}}
#card.text-only #column{{align-items:center;text-align:center;gap:40px}}
#card.text-only .chip{{align-self:center}}
.chip{{align-self:flex-start;font-size:28px;font-weight:800;padding:6px 20px;border-radius:999px;background:#0a66c2;color:#fff}}
#headline{{font-size:{rules['headline_font_size']}px;line-height:1.2;font-weight:800;text-wrap:balance;word-break:keep-all}}
.project{{font-size:34px;font-weight:700}} .date{{font-size:28px;opacity:.85}}
#image{{position:absolute;left:{box['x']}px;top:{box['y']}px;width:{box['width']}px;height:{box['height']}px;object-fit:cover;border-radius:28px;border:6px solid #fff;box-shadow:0 14px 40px rgba(0,0,0,.35);box-sizing:border-box}}
</style><div id="card" class="{'' if image else 'text-only'}"><div id="scrim"></div><div id="column"><div class="chip">{_escape(card['chip'])}</div><div id="headline">{_escape(card['headline'])}</div>{meta}</div>{f'<img id="image" src="{image}">' if image else ''}</div>
<pre id="measure" hidden></pre><script>
const config = {config};
function toneOf(done) {{
  if (config.tone !== "auto") return done(config.tone);
  if (!config.ground) return done("dark");
  const picture = new Image();
  picture.onload = () => {{
    const canvas = document.createElement("canvas"); canvas.width = config.rules.width; canvas.height = config.rules.height;
    const context = canvas.getContext("2d"), scale = Math.max(canvas.width / picture.width, canvas.height / picture.height);
    context.drawImage(picture, (canvas.width - picture.width * scale) / 2, (canvas.height - picture.height * scale) / 2, picture.width * scale, picture.height * scale);
    const r = config.rules.text_column, pixels = context.getImageData(r.x, r.y, r.width, r.height).data; let sum = 0;
    for (let i = 0; i < pixels.length; i += 4) sum += (0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2]) / 255;
    done(sum / (pixels.length / 4) < config.rules.tone_dark_ground_below ? "light" : "dark");
  }};
  picture.onerror = () => done("dark"); picture.src = config.ground;
}}
toneOf((tone) => {{
  if (tone === "light") document.getElementById("card").classList.add("light");
  document.fonts.ready.then(() => {{
    const headline = document.getElementById("headline"), range = document.createRange(); range.selectNodeContents(headline);
    const rects = [...range.getClientRects()], column = document.getElementById("column").getBoundingClientRect();
    const all = [...document.querySelectorAll("#column > *")].map((e) => e.getBoundingClientRect());
    document.getElementById("measure").textContent = JSON.stringify({{tone, lines: new Set(rects.map((q) => Math.round(q.top))).size,
      fontSize: parseFloat(getComputedStyle(headline).fontSize), right: Math.max(...all.map((q) => q.right)), left: Math.min(...all.map((q) => q.left)),
      top: Math.min(...all.map((q) => q.top)), bottom: Math.max(...all.map((q) => q.bottom))}});
  }});
}});
</script>"""


def check_card(measured: dict, rules: dict, has_picture: bool = True) -> list[dict]:
    """Checks: text inside its column, clear of the picture, headline large enough, at most 3 lines"""
    column, box = rules["text_column"], rules["image_box"]
    return [
        {"name": "inside_text_column", "passed": measured["left"] >= column["x"] - 1 and measured["right"] <= column["x"] + column["width"] + 1
         and measured["top"] >= column["y"] - 1 and measured["bottom"] <= column["y"] + column["height"] + 1,
         "detail": f"text x {measured['left']:.0f}-{measured['right']:.0f}, y {measured['top']:.0f}-{measured['bottom']:.0f}"},
        {"name": "clear_of_picture", "passed": not has_picture or measured["right"] <= box["x"], "detail": f"picture starts at x {box['x']}"},
        {"name": "headline_large_enough", "passed": measured["fontSize"] >= rules["min_headline_font_size"], "detail": f"{measured['fontSize']:.0f} px"},
        {"name": "headline_at_most_3_lines", "passed": measured["lines"] <= rules["max_headline_lines"], "detail": f"{measured['lines']} line(s)"},
    ]


def render_card(card: dict, out_path: str | None) -> dict:
    """card spec > checks (> PNG 1200x627 when out_path is given and every check passed)"""
    rules = layout_for(card, load_rules())
    problems = [f"{key} file not found" for key in ("ground", "image") if card.get(key) and not Path(card[key]).is_file()]
    if not card.get("headline") or not card.get("chip"):
        problems.append("headline and chip are needed")
    # 카드 글자도 같은 규칙 (본인이 쓴 말은 card.said 로)
    problems += [f"{p['check']} {p['detail']}" for key in ("headline", "project") for p in natural.check(str(card.get(key, "")), str(card.get("said", "")), "banner")]
    if problems:
        return {"ok": False, "code": "bad_card_spec", "summary": "; ".join(problems), "next": "fix the card spec"}
    work = Path(tempfile.mkdtemp(prefix="pro-linkedin-card-"))
    try:
        html_path = work / "card.html"
        html_path.write_text(card_html(card, rules), encoding="utf-8")
        measured = banner.measure(html_path, work / "profile")
        checks = check_card(measured, rules, bool(card.get("image")))
        failed = [c["name"] for c in checks if not c["passed"]]
        result = {"ok": not failed, "code": "ok" if not failed else "card_text_unsafe", "tone": measured["tone"], "checks": checks,
                  "summary": "card text is inside every zone" if not failed else "card breaks: " + ", ".join(failed),
                  "next": None if not failed else "shorten the result line or the project name"}
        if out_path and not failed:
            target = Path(out_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            banner.chrome_run([f"--window-size={rules['width']},{rules['height']}", f"--virtual-time-budget={banner.MEASURE_BUDGET_MILLISECONDS}",
                               f"--screenshot={target}", html_path.as_uri()], work / "profile")
            size = banner.png_size(target)
            if tuple(size) != (rules["width"], rules["height"]):
                return {**result, "ok": False, "code": "card_size_wrong", "summary": f"PNG is {size[0]}x{size[1]}"}
            result.update(png=str(target), picture_text=f"card: {card['chip']} / {card['headline']}", size=list(size), summary=f"card written: {target} ({size[0]}x{size[1]}), tone {measured['tone']}")
        return result
    finally:
        shutil.rmtree(work, ignore_errors=True)

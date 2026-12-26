"""banner tiles: the person's own screen files + one brand colour > one 1200x627 Featured picture each, and one sheet to look at
Screens are placed whole: never cut, blurred or changed. Nothing is saved to LinkedIn"""
from __future__ import annotations

import html
import json
import re
import shutil
import tempfile
from pathlib import Path

from linkedin_ops import banner, banner_lines, natural, paths

COLOUR = re.compile(r"#[0-9a-fA-F]{6}")


def problems(spec: dict, rules: dict) -> list[str]:
    """Spec problems before any browser starts"""
    tiles = spec.get("tiles")
    if not isinstance(tiles, list) or not 1 <= len(tiles) <= rules["max_tiles"]:
        return [f"tiles must be a list of 1 to {rules['max_tiles']}"]
    found = [] if COLOUR.fullmatch(str(spec.get("color", ""))) else ["color must be one brand colour like #143529"]
    for number, tile in enumerate(tiles, 1):
        screens = tile.get("screens")
        if not isinstance(screens, list) or not 1 <= len(screens) <= 2:
            found.append(f"tile {number}: screens must be 1 or 2 picture files")
        elif not all(Path(str(screen)).expanduser().is_file() for screen in screens):
            found.append(f"tile {number}: screen file not found")
        title = str(tile.get("title", "")).strip()
        if banner.count_words(title) > rules["max_title_words"]:
            found.append(f"tile {number}: title has {banner.count_words(title)} words; at most {rules['max_title_words']}")
        if title:
            found += [f"tile {number}: {p['check']} {p['detail']}" for p in natural.check(title, str(spec.get("said", "")), "banner")]
    return found


def _ink(colour: str) -> str:
    """White or near black, whichever reads better on the colour"""
    linear = [v / 3294.6 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in bytes.fromhex(colour[1:])]
    luminance = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    return "#fff" if 1.05 / (luminance + 0.05) >= (luminance + 0.05) / 0.0556 else "#111"


def _html(tile: dict, colour: str, rules: dict, all_rules: dict) -> str:
    title = str(tile.get("title", "")).strip()
    images = "".join(f'<img src="{banner.image_data_uri(str(Path(screen).expanduser()))}">' for screen in tile["screens"])
    heading = f"<h1>{html.escape(title)}</h1>" if title else ""
    margin, gap, side_margin, side_gap = rules["margin"], rules["gap"], rules["side_margin"], rules["side_gap"]
    # 옆에 놓을 때의 제목: 뜻으로 나눈 1~2줄 (낱말 안에서는 끊지 않음)
    lines = "<br>".join(html.escape(line) for line in banner_lines.choose_lines(title, all_rules)) if title else ""
    wide = (rules["width"] - 2 * margin - gap * (len(tile["screens"]) - 1)) // len(tile["screens"])
    # 회색 테두리 + 그림자: 바탕색과 화면색이 같아도 화면의 끝이 보임
    return f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;width:{rules['width']}px;height:{rules['height']}px;overflow:hidden;background:{colour}}}
body{{display:flex;flex-direction:column;align-items:center;gap:{gap}px;box-sizing:border-box;padding:{margin}px;font-family:{all_rules['font_family']}}}
body.side{{flex-direction:row;gap:{side_gap}px;padding:{side_margin}px {margin}px}}
.side h1{{flex:1;min-width:0;text-align:left}}
.side #screens{{flex:none}}
h1{{margin:0;flex:none;max-width:100%;text-align:center;word-break:keep-all;white-space:nowrap;font-size:{rules['title_font_size']}px;line-height:1.2;font-weight:800;color:{_ink(colour)}}}
#screens{{flex:1;min-height:0;align-self:stretch;display:flex;justify-content:center;align-items:center;gap:{gap}px;position:relative}}
img{{display:block;width:auto;height:auto;max-width:{wide}px;border-radius:12px;box-shadow:0 0 0 3px rgba(128,128,128,.6),0 18px 44px rgba(0,0,0,.4)}}
</style>{heading}<div id="screens">{images}</div><pre id="measure" hidden></pre><script>
addEventListener('load', () => document.fonts.ready.then(() => {{
  const heading = document.querySelector('h1'), area = document.getElementById('screens'), images = [...document.images];
  // 세로로 긴 화면 하나와 제목: 제목은 왼쪽, 화면은 오른쪽에 거의 카드 높이로
  const isSide = !!heading && images.length === 1 && images[0].naturalHeight >= images[0].naturalWidth * {rules['side_from_height_to_width']};
  if (isSide) {{
    document.body.className = 'side';
    heading.innerHTML = {json.dumps(lines).replace("</", "<\\/")};
    const height = Math.min(area.clientHeight, images[0].naturalHeight);
    images[0].style.height = height + 'px';
    images[0].style.width = Math.round(images[0].naturalWidth * height / images[0].naturalHeight) + 'px';
  }}
  const overflows = () => heading && heading.scrollWidth > (isSide ? heading.clientWidth : {rules['width'] - 2 * margin});
  for (let size = {rules['title_font_size']}; size > {rules['title_min_font_size']} && overflows(); ) heading.style.fontSize = (size -= 4) + 'px';
  const fits = !overflows(), room = area.clientHeight;
  if (!isSide) images.forEach((image) => image.style.maxHeight = room + 'px');
  document.getElementById('measure').textContent = JSON.stringify({{fits, sizes: images.map((i) => i.naturalWidth ? [i.clientWidth, i.clientHeight] : [0, 0])}});
}}));
</script>"""


def _sheet(pictures: list[Path], rules: dict) -> str:
    """Every tile large and at the width of a Featured card"""
    rows = "".join(f'<div style="display:flex;gap:20px;align-items:flex-start;margin-bottom:16px;font:13px sans-serif;color:#555">'
                   f'<img src="{banner.image_data_uri(str(p))}" width="{rules["sheet_large_width"]}">'
                   f'<div><img src="{banner.image_data_uri(str(p))}" width="{rules["card_width"]}" style="display:block">'
                   f'{p.name}, at card size ({rules["card_width"]} px)</div></div>' for p in pictures)
    return f'<!doctype html><meta charset="utf-8"><body style="margin:0;padding:20px;background:#f4f2ee">{rows}'


def put_over(shot: Path, target: Path) -> None:
    """A picture drawn elsewhere takes the place of the one in --out, after a dated copy of that one is kept"""
    paths.keep_former(target)
    shutil.copyfile(shot, target)


def draw(page: Path, target: Path, width: int, height: int, work: Path) -> bool:
    """Drawn beside the page first: the file in --out changes only when there is a new picture for it"""
    shot = work / "shot.png"
    shot.unlink(missing_ok=True)
    banner.chrome_run([f"--window-size={width},{height}", f"--virtual-time-budget={banner.MEASURE_BUDGET_MILLISECONDS}",
                       f"--screenshot={shot}", page.as_uri()], work / "profile")
    if not shot.is_file():
        return False
    put_over(shot, target)
    return True


def build(spec: dict, folder: str) -> dict:
    """One that does not work names its reason, the others are still drawn. A file already in the folder is
    written over only by a picture really drawn now, after a dated copy of it is kept"""
    all_rules = banner.load_rules()
    rules = all_rules["tiles"]
    found = problems(spec, rules)
    if found:
        return {"ok": False, "code": "bad_tile_spec", "summary": "; ".join(found), "problems": found, "next": "fix the spec, then run it again"}
    out = Path(folder).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    names = [out / f"tile-{n}.png" for n in range(1, len(spec["tiles"]) + 1)] + [out / "tiles-sheet.png"]
    screens = {Path(screen).expanduser().resolve() for tile in spec["tiles"] for screen in tile["screens"]}
    if screens & {path.resolve() for path in names}:
        return {"ok": False, "code": "bad_tile_spec", "summary": "a screen file is named like a tile in --out", "next": "give another --out folder"}
    drawn, left_out = [], []
    work = Path(tempfile.mkdtemp(prefix="pro-linkku-tiles-"))
    try:
        for number, tile in enumerate(spec["tiles"], 1):
            page, png = work / f"tile-{number}.html", out / f"tile-{number}.png"
            page.write_text(_html(tile, spec["color"], rules, all_rules), encoding="utf-8")
            measured = banner.measure(page, work / "profile")
            if not measured["fits"]:
                left_out.append(f"tile {number}: the title does not fit even at {rules['title_min_font_size']} px; use shorter words")
            elif any(min(size) == 0 for size in measured["sizes"]):
                left_out.append(f"tile {number}: a screen file is not a picture the browser can read")
            elif any(min(size) < rules["min_screen_side"] for size in measured["sizes"]):
                left_out.append(f"tile {number}: a screen would be under {rules['min_screen_side']} px (too long, too wide or too small); "
                                "give a shorter capture, one screen, or no title")
            elif not draw(page, png, rules["width"], rules["height"], work):
                left_out.append(f"tile {number}: the browser did not draw it")
            else:
                drawn.append({"tile": number, "png": str(png), "title": str(tile.get("title", "")).strip(), "screens": tile["screens"]})
        sheet = None
        if drawn:
            page, sheet = work / "sheet.html", out / "tiles-sheet.png"
            page.write_text(_sheet([Path(t["png"]) for t in drawn], rules), encoding="utf-8")
            row = rules["sheet_large_width"] * rules["height"] // rules["width"] + 16
            if not draw(page, sheet, rules["sheet_large_width"] + rules["card_width"] + 60, row * len(drawn) + 40, work):
                sheet = None
    finally:
        shutil.rmtree(work, ignore_errors=True)
    not_drawn = "".join(f"; not drawn, tell the person: {reason}" for reason in left_out)
    return {"ok": bool(drawn), "code": "ok" if drawn else "no_tile_fits", "tiles": drawn, "left_out": left_out,
            "sheet": str(sheet) if sheet else None, "summary": f"{len(drawn)} tiles drawn; nothing is saved to LinkedIn" + not_drawn,
            "next": "first look at each screen for names, mail addresses, chats or other people's data; say what you see and ask before going further "
                    "(nothing was blurred or changed). Then show the sheet; after the pick, each tile-N.png is the `picture` of its card in `featured preview`"
                    if drawn else "change the spec, then run it again"}


def command(raw: str, folder: str | None) -> dict:
    if not folder:
        return {"ok": False, "code": "bad_args", "error": "tiles needs --out FOLDER", "next": "banner tiles --input - --out tiles"}
    return build(json.loads(raw), folder)

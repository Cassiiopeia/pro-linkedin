"""HTML of the design pictures: plain flat layouts, real screens only; the browser picks the ground colour and fits the type"""
import html
import json

# 브랜드색: 지정색이 없으면 첫 화면의 채도 있는 색 평균, 그것을 어둡고 차분하게
COLOR_JS = """
function hsl(r, g, b) { r/=255; g/=255; b/=255; const max=Math.max(r,g,b), min=Math.min(r,g,b), l=(max+min)/2, d=max-min;
  if (!d) return [0, 0, l]; const s = d / (1 - Math.abs(2*l-1)); let h = max===r ? ((g-b)/d)%6 : max===g ? (b-r)/d+2 : (r-g)/d+4; return [(h*60+360)%360, s, l]; }
function load(src) { return new Promise((done) => { const i = new Image(); i.onload = () => done(i); i.onerror = () => done(null); i.src = src; }); }
async function brandColor(given, src, fallback) {
  if (given) return given;
  const image = src && await load(src); if (!image) return fallback;
  const c = document.createElement("canvas"); c.width = 48; c.height = 48; const x = c.getContext("2d"); x.drawImage(image, 0, 0, 48, 48);
  const p = x.getImageData(0, 0, 48, 48).data; let r = 0, g = 0, b = 0, n = 0;
  for (let i = 0; i < p.length; i += 4) { const [, s, l] = hsl(p[i], p[i+1], p[i+2]); if (s > .35 && l > .2 && l < .8) { r += p[i]; g += p[i+1]; b += p[i+2]; n++; } }
  if (n < 24) return fallback;
  const [h, s] = hsl(r/n, g/n, b/n); return `hsl(${Math.round(h)}, ${Math.round(Math.min(s, .5)*100)}%, 22%)`;
}
// decode() 는 virtual time 에서 큰 그림에 안 끝날 수 있어 onload 로 대기
function ready(images) { return Promise.all(images.map((i) => i.complete ? null : new Promise((done) => { i.onload = i.onerror = done; }))); }
"""


def _page(width: int, height: int, font: str, css: str, body: str, script: str) -> str:
    return f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;font-family:{font}}}
#canvas{{position:relative;width:{width}px;height:{height}px;overflow:hidden}}
{css}</style><div id="canvas">{body}</div><pre id="measure" hidden></pre><script>{COLOR_JS}
(async () => {{ {script} }})();</script>"""


def banner_page(direction: str, spec: dict, rules: dict, banner_rules: dict, pictures: list[str]) -> str:
    """direction type|screens|list > 1584x396 page; the text stays in the banner safe region"""
    region = banner_rules["text_region"]
    lines = "<br>".join(html.escape(line) for line in spec["lines"])
    names = " · ".join(html.escape(name) for name in spec["list_names"])
    icons = "".join(f'<img src="{src}">' for src in pictures[:rules["banner"]["max_icons"]]) if direction == "screens" else ""
    css = f"""#text{{position:absolute;left:{region['x']}px;top:{region['y']}px;width:{region['width']}px;line-height:{banner_rules['line_height']};white-space:nowrap}}
#line{{display:inline-block;font-weight:800;font-size:{banner_rules['font_size']}px}}
#list{{display:block;width:max-content;margin-top:10px;font-weight:500;font-size:{rules['banner']['list_font_size']}px;opacity:.75}}
#row{{position:absolute;right:250px;top:40px;height:316px;display:flex;gap:20px;align-items:center}}
#row img{{height:316px;width:auto;max-width:230px;object-fit:cover;object-position:top;border-radius:18px;box-shadow:0 8px 24px rgba(0,0,0,.18)}}"""
    text = f'<div id="text"><span id="line">{lines}</span>{f"<span id=list>{names}</span>" if direction == "list" else ""}</div>'
    script = f"""const rules = {json.dumps(rules)}, direction = {json.dumps(direction)};
  const canvas = document.getElementById("canvas");
  if (direction === "type") {{ canvas.style.background = await brandColor({json.dumps(spec.get("color"))}, {json.dumps(pictures[0] if pictures else "")}, rules.fallback_color); canvas.style.color = "#fff"; }}
  else {{ canvas.style.background = direction === "screens" ? rules.light_ground : "#fff"; canvas.style.color = rules.ink; }}
  await ready([...document.images]);
  await document.fonts.ready;
  const box = document.getElementById("text"), line = document.getElementById("line"), list = document.getElementById("list");
  let size = {banner_rules['font_size']};
  const widest = () => Math.max(line.getBoundingClientRect().width, list ? list.getBoundingClientRect().width : 0);
  while (size > {banner_rules['min_font_size']} && (widest() > {region['width']} || box.getBoundingClientRect().height > {region['height']})) line.style.fontSize = (--size) + "px";
  // 목록이 넘치면 뒤 이름부터 뺀다
  while (list && list.getBoundingClientRect().width > {region['width']} && list.textContent.includes(" · ")) list.textContent = list.textContent.split(" · ").slice(0, -1).join(" · ");
  const range = document.createRange(); range.selectNodeContents(box);
  const rects = [...range.getClientRects()], outer = box.getBoundingClientRect();
  document.getElementById("measure").textContent = JSON.stringify({{left: Math.min(...rects.map((q) => q.left)), right: Math.max(...rects.map((q) => q.right)),
    top: outer.top, bottom: outer.bottom, lines: {len(spec["lines"])}, fontSize: size}});"""
    return _page(banner_rules["width"], banner_rules["height"], banner_rules["font_family"], css, f'<div id="row">{icons}</div>{text}', script)


def tile_page(project: dict, rules: dict, font: str, pictures: list[str], logo: str) -> str:
    """One project > 1200x628 tile: brand-colour ground, one or two real screens large, at most a short title"""
    tile = rules["tile"]
    title = html.escape(project.get("title", ""))
    shots = "".join(f'<img class="shot" src="{src}">' for src in pictures[:tile["max_screens"]])
    logo_tag = f'<img id="logo" src="{logo}">' if logo else ""
    css = """#canvas{color:#fff}
#head{position:absolute;left:56px;top:48px;display:flex;gap:18px;align-items:center;font-size:44px;font-weight:700}
#logo{height:60px;width:60px;border-radius:14px}
.shot{position:absolute;border-radius:22px;box-shadow:0 18px 48px rgba(0,0,0,.35)}"""
    script = f"""const canvas = document.getElementById("canvas");
  canvas.style.background = await brandColor({json.dumps(project.get("color"))}, {json.dumps(pictures[0] if pictures else "")}, {json.dumps(rules["fallback_color"])});
  const shots = [...document.querySelectorAll(".shot")];
  await ready(shots);
  const top = {json.dumps(bool(title or logo))} ? 150 : 48;
  const isWide = shots[0].naturalWidth / shots[0].naturalHeight > 1.2;
  if (isWide) {{ const s = shots[0]; s.style.width = "1088px"; s.style.left = "56px"; s.style.top = top + "px"; shots.slice(1).forEach((x) => x.remove()); }}
  else shots.forEach((s, n) => {{ s.style.width = "360px"; s.style.top = (top + n * 36) + "px";
    s.style.left = (shots.length === 1 ? 420 : 210 + n * 420) + "px"; }});
  document.getElementById("measure").textContent = "{{}}";"""
    return _page(tile["width"], tile["height"], font, css, f'<div id="head">{logo_tag}<span>{title}</span></div>{shots}', script)

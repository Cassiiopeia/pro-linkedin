"""Banner maker: spec > HTML 1584x396 > PNG via headless Chrome, plus a text safe-zone check (desktop, phone 375 px)
Stand-alone headless Chrome with its own temp profile; never the signed-in browser. Standard library only."""
import base64
import json
import mimetypes
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from linkedin_ops.input_text import read_input
from linkedin_ops import banner_lines, chrome, natural

RULES_FILE = Path(__file__).with_name("banner_rules.json")
MEASURE_BUDGET_MILLISECONDS = 4000
CHROME_RUN_TIMEOUT_SECONDS = 60  # 배너 창 한 번 실행 상한


def load_rules() -> dict:
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


def image_data_uri(path: str) -> str:
    """Picture as a data URI (a file:// picture blocks reading pixels for the tone)"""
    mime = mimetypes.guess_type(path)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(Path(path).read_bytes()).decode()}"


def count_words(text: str) -> int:
    return len(text.split())


def validate_spec(spec: dict, rules: dict) -> list[str]:
    """Spec problems before any browser starts (template, words, picture files)"""
    problems = []
    if spec.get("template") not in rules["templates"]:
        problems.append(f"template must be one of {', '.join(rules['templates'])}")
    text = str(spec.get("text", "")).strip()
    if not text:
        problems.append("text is empty")
    elif count_words(text) > rules["max_words"]:
        problems.append(f"text has {count_words(text)} words; at most {rules['max_words']}")
    problems += [f"{p['check']} {p['detail']}" for p in natural.check(text, str(spec.get("said", "")), "banner")]
    if spec.get("line"):
        problems += [f"{p['check']} {p['detail']}" for p in natural.check(str(spec["line"]), str(spec.get("said", "")), "banner")]
    if spec.get("template") == "proof" and not spec.get("proof_image"):
        problems.append("template proof needs proof_image (the user's own screenshot)")
    if spec.get("lines"):
        if " ".join(spec["lines"]).split() != text.split():
            problems.append("lines must be exactly the text, only broken differently")
        problems += banner_lines.bad_breaks([str(line) for line in spec["lines"]], rules)
    for key in ("ground", "proof_image"):
        if spec.get(key) and not Path(spec[key]).is_file():
            problems.append(f"{key} file not found")
    return problems


def _lines_of(spec: dict, rules: dict) -> list[str]:
    """Given lines (checked) or the best break by meaning"""
    return [str(line) for line in spec["lines"]] if spec.get("lines") else banner_lines.choose_lines(str(spec["text"]).strip(), rules)


def _html(spec: dict, rules: dict) -> str:
    region, proof = rules["text_region"], rules["proof_box"]
    ground = image_data_uri(spec["ground"]) if spec.get("ground") else ""
    proof_image = image_data_uri(spec["proof_image"]) if spec.get("proof_image") and spec["template"] == "proof" else ""
    fallback_color = spec.get("ground_color", "#eef1f4")
    lines = _lines_of(spec, rules)
    text_html = "<br>".join(line.replace("&", "&amp;").replace("<", "&lt;") for line in lines)
    config = json.dumps({"rules": rules, "tone": spec.get("tone", "auto")})
    line = str(spec.get("line", "")).replace("&", "&amp;").replace("<", "&lt;")
    line_html = f'<div id="line">{line}</div>' if line else ""
    return f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;width:{rules['width']}px;height:{rules['height']}px;overflow:hidden;background:{fallback_color}}}
#banner{{position:relative;width:{rules['width']}px;height:{rules['height']}px;background:{fallback_color} url({ground!r}) center/cover no-repeat;overflow:hidden}}
#text{{position:absolute;left:{region['x']}px;top:{region['y']}px;width:{region['width']}px;font:800 {rules['font_size']}px/{rules['line_height']} {rules['font_family']};white-space:nowrap;color:#111}}
#text.light{{color:#fff;text-shadow:0 1px 8px rgba(0,0,0,.35)}}
#line{{position:absolute;left:{region['x']}px;top:{region['y'] + region['height']}px;width:{region['width']}px;font:500 {rules['min_font_size']}px/1.2 {rules['font_family']};white-space:nowrap;overflow:hidden;color:#444}}
#text.light + #line{{color:#dfe6e2}}
#proof{{position:absolute;left:{proof['x']}px;top:{proof['y']}px;width:{proof['width']}px;height:{proof['height']}px;object-fit:cover;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.35)}}
</style><div id="banner"><div id="text">{text_html}</div>{line_html}{f'<img id="proof" src="{proof_image}">' if proof_image else ''}</div>
<pre id="measure" hidden></pre><script>
const config = {config};
const ground = {json.dumps(ground)};
// 밝기(0~1) > 글자색: 어두운 바탕이면 흰 글자
const toneOfLuma = (luma) => luma < config.rules.tone_dark_ground_below ? "light" : "dark";
const lumaOf = (r, g, b) => (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
function toneOf(done) {{
  if (config.tone !== "auto") return done(config.tone === "light" ? "light" : "dark");
  if (!ground) return done(toneOfLuma(lumaOf(...getComputedStyle(document.getElementById("banner")).backgroundColor.match(/[0-9.]+/g))));
  const picture = new Image();
  picture.onload = () => {{
    const canvas = document.createElement("canvas"); canvas.width = config.rules.width; canvas.height = config.rules.height;
    const context = canvas.getContext("2d");
    const scale = Math.max(canvas.width / picture.width, canvas.height / picture.height);
    context.drawImage(picture, (canvas.width - picture.width * scale) / 2, (canvas.height - picture.height * scale) / 2, picture.width * scale, picture.height * scale);
    const r = config.rules.text_region, pixels = context.getImageData(r.x, r.y, r.width, r.height).data; let sum = 0;
    for (let i = 0; i < pixels.length; i += 4) sum += lumaOf(pixels[i], pixels[i + 1], pixels[i + 2]);
    done(toneOfLuma(sum / (pixels.length / 4)));
  }};
  picture.onerror = () => done("dark"); picture.src = ground;
}}
toneOf((tone) => {{
  const text = document.getElementById("text"); if (tone === "light") text.classList.add("light");
  document.fonts.ready.then(() => {{
    const box = text.getBoundingClientRect(), range = document.createRange(); range.selectNodeContents(text);
    const rects = [...range.getClientRects()], right = Math.max(...rects.map((q) => q.right)), left = Math.min(...rects.map((q) => q.left));
    document.getElementById("measure").textContent = JSON.stringify({{tone, left, top: box.top, right, bottom: box.bottom, lines: new Set(rects.map((q) => Math.round(q.top))).size, fontSize: parseFloat(getComputedStyle(text).fontSize)}});
    document.body.setAttribute("data-measured", "1");
  }});
}});
</script>"""


def absolute_screenshot(argument: str) -> str:
    """Chrome on Windows does not resolve a relative --screenshot path against the caller's folder"""
    flag, separator, path = argument.partition("=")
    return f"{flag}={Path(path).resolve()}" if flag == "--screenshot" and separator else argument


HANGUL = re.compile("[\uac00-\ud7a3]")
# 서로 다른 두 글자가 똑같이 그려지면 글꼴이 없어 빈 네모가 나온 것
FONT_PROBE_PAGE = """<!doctype html><meta charset="utf-8"><canvas id="c" width="80" height="80"></canvas><pre id="measure"></pre><script>
const draw = letter => { const pen = document.getElementById('c').getContext('2d'); pen.clearRect(0, 0, 80, 80);
  pen.font = "48px 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"; pen.fillText(letter, 8, 60); return pen.canvas.toDataURL(); };
document.getElementById('measure').textContent = JSON.stringify({is_drawn: draw('LETTER_ONE') !== draw('LETTER_TWO')});
</script>"""
FONT_PROBE_LETTERS = ("\uac00", "\ud7a3")


def require_korean_font(profile: Path) -> None:
    """A picture with Korean text on a computer without a Korean font shows empty boxes: stop before it is made"""
    probe = profile.parent / "font-probe.html"
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text(FONT_PROBE_PAGE.replace("LETTER_ONE", FONT_PROBE_LETTERS[0]).replace("LETTER_TWO", FONT_PROBE_LETTERS[1]), encoding="utf-8")
    if not measure(probe, profile)["is_drawn"]:
        raise chrome.BrowserError("korean_font_missing", "this computer has no font with Korean; the picture was not made",
                                  "install a Korean font (for example Noto Sans CJK), then the same command again")


def chrome_run(arguments: list[str], profile: Path, timeout: int = CHROME_RUN_TIMEOUT_SECONDS) -> subprocess.CompletedProcess:
    """Own headless Chrome with a throw-away profile (never the signed-in window)"""
    if any(argument.startswith("--screenshot") for argument in arguments):
        source = Path(url2pathname(urlsplit(arguments[-1]).path))
        if source.is_file() and HANGUL.search(source.read_text(encoding="utf-8")):
            require_korean_font(profile)
    command = [chrome.executable(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
               f"--user-data-dir={profile}", *map(absolute_screenshot, arguments)]
    if sys.platform == "win32":  # an elevated caller: Chrome would relaunch itself and the picture or DOM is lost
        command.insert(1, "--do-not-de-elevate")
    # utf-8 explicit: Windows decodes with cp1252 otherwise and the Korean DOM dump breaks the read
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def measure(html_path: Path, profile: Path) -> dict:
    """Text box and tone as the browser lays it out"""
    done = chrome_run([f"--virtual-time-budget={MEASURE_BUDGET_MILLISECONDS}", "--dump-dom", html_path.as_uri()], profile)
    found = re.search(r'<pre id="measure"[^>]*>(.*?)</pre>', done.stdout, re.S)
    if not found or not found.group(1).strip():
        raise RuntimeError("the page was not measured (Chrome returned no result)")
    return json.loads(found.group(1))


def check_safe_zones(measured: dict, rules: dict) -> list[dict]:
    """Checks: inside text region, clear of desktop photo, inside phone crop, clear of phone photo, readable size at 375 px"""
    left, right, top, bottom = measured["left"], measured["right"], measured["top"], measured["bottom"]
    region, photo, crop, phone_photo = rules["text_region"], rules["desktop_photo_zone"], rules["phone_crop"], rules["phone_photo_zone"]

    def overlaps(zone):
        return left < zone["x"] + zone["width"] and right > zone["x"] and top < zone["y"] + zone["height"] and bottom > zone["y"]

    phone_scale = rules["phone_width_px"] / crop["width"]
    phone_font = measured["fontSize"] * phone_scale
    return [
        {"name": "inside_text_region", "passed": left >= region["x"] - 1 and right <= region["x"] + region["width"] + 1
         and top >= region["y"] - 1 and bottom <= region["y"] + region["height"] + 1,
         "detail": f"text x {left:.0f}-{right:.0f}, y {top:.0f}-{bottom:.0f}; region x {region['x']}-{region['x'] + region['width']}, y {region['y']}-{region['y'] + region['height']}"},
        {"name": "clear_of_desktop_photo", "passed": not overlaps(photo), "detail": "profile photo zone lower left"},
        {"name": "inside_phone_crop", "passed": left >= crop["x"] and right <= crop["x"] + crop["width"], "detail": f"phone shows x {crop['x']}-{crop['x'] + crop['width']}"},
        {"name": "clear_of_phone_photo", "passed": not overlaps(phone_photo), "detail": "profile photo zone on the phone"},
        {"name": "readable_at_375px", "passed": phone_font >= rules["min_phone_font_px"] and measured["fontSize"] >= rules["min_font_size"],
         "detail": f"font {measured['fontSize']:.0f} px at 1584 = {phone_font:.1f} px on a 375 px phone"},
        {"name": "at_most_two_lines", "passed": measured["lines"] <= rules["max_lines"], "detail": f"{measured['lines']} line(s)"},
    ]


def png_size(path: Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    return struct.unpack(">II", header[16:24])


def build(spec: dict, out_path: str | None, rules: dict | None = None) -> dict:
    """spec > checks (> PNG when out_path is given and every check passed)"""
    rules = rules or load_rules()
    problems = validate_spec(spec, rules)
    if problems:
        return {"ok": False, "code": "bad_banner_spec", "summary": "; ".join(problems), "problems": problems,
                "next": "fix the spec and run `banner check` again"}
    work = Path(tempfile.mkdtemp(prefix="pro-linkku-banner-"))
    try:
        html_path = work / "banner.html"
        html_path.write_text(_html(spec, rules), encoding="utf-8")
        measured = measure(html_path, work / "profile")
        checks = check_safe_zones(measured, rules)
        failed = [c["name"] for c in checks if not c["passed"]]
        result = {"ok": not failed, "code": "ok" if not failed else "banner_text_unsafe", "tone": measured["tone"], "checks": checks,
                  "summary": "banner text is inside every safe zone" if not failed else "banner text breaks: " + ", ".join(failed),
                  "next": None if not failed else "shorten the text or the lines, then check again"}
        if out_path and not failed:
            target = Path(out_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            chrome_run([f"--window-size={rules['width']},{rules['height']}", f"--virtual-time-budget={MEASURE_BUDGET_MILLISECONDS}",
                         f"--screenshot={target}", html_path.as_uri()], work / "profile")
            width, height = png_size(target)
            if (width, height) != (rules["width"], rules["height"]):
                return {**result, "ok": False, "code": "banner_size_wrong", "summary": f"PNG is {width}x{height}, not {rules['width']}x{rules['height']}"}
            result.update(png=str(target), size=[width, height], summary=f"banner written: {target} ({width}x{height}), tone {measured['tone']}")
        return result
    finally:
        shutil.rmtree(work, ignore_errors=True)


def banner_command(args) -> dict:
    """banner check|render|directions: the spec JSON (template, text, ground, proof_image) in; checks and 1584x396 PNGs out"""
    raw = read_input(args.input)
    if args.action == "directions":
        from linkedin_ops import banner_directions
        if not args.out:
            return {"ok": False, "code": "bad_args", "error": "directions needs --out FOLDER", "next": "banner directions --input - --out banners"}
        return banner_directions.build(json.loads(raw), args.out)
    return build(json.loads(raw), args.out if args.action == "render" else None)

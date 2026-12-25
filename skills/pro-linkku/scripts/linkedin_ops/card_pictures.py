"""Featured card picture: candidates (given, share picture of the page, store and site screens) > checks > one 1200x627 PNG
A picture LinkedIn would cut is never used as it is: it is placed whole on a background with the product's name"""
from __future__ import annotations

import hashlib
import html
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urljoin

from linkedin_ops import banner, projects_shots

WIDTH, HEIGHT = 1200, 627
MINIMUM_WIDTH = 600
CUT_TOLERANCE = 0.08  # 1.91:1 과 이만큼 넘게 다르면 LinkedIn 틀에서 잘림
BLANK_SHARE = 0.98  # 한 가지 색이 이 비율을 넘으면 빈 그림
PAGE_BYTES = 200_000
META = re.compile(r"<(?:meta|link)\s[^>]*>", re.IGNORECASE)
ATTRIBUTE = re.compile(r'([\w:-]+)\s*=\s*"([^"]*)"')


def _tags(text: str) -> list[dict]:
    return [{name.lower(): html.unescape(value) for name, value in ATTRIBUTE.findall(tag)} for tag in META.findall(text)]


def _page(url: str) -> tuple[list[dict], str]:
    body, final = projects_shots.open_url(url, PAGE_BYTES)
    return read_tags(body), final


def _meta(tags: list[dict], name: str) -> str:
    return next((t.get("content", "") for t in tags if name in (t.get("property"), t.get("name"))), "")


def page_picture(tags: list[dict], address: str) -> str:
    """The page's share image (og:image) as a full address; empty when it names none"""
    picture = _meta(tags, "og:image")
    return urljoin(address, picture) if picture else ""


def read_tags(body: bytes) -> list[dict]:
    return _tags(body.decode("utf-8", "replace"))


def share_picture(link: str, language: str) -> tuple[str | None, str]:
    """(og:image address, the product name the page writes); the page in the profile's language comes first"""
    tags, final = _page(link)
    other = next((t.get("href") for t in tags if t.get("rel") == "alternate" and t.get("hreflang", "").lower().startswith(language)), None)
    if other and urljoin(final, other) != final:
        try:
            localized, address = _page(urljoin(final, other))
            if _meta(localized, "og:image"):
                tags, final = localized, address
        except OSError:
            pass
    return page_picture(tags, final) or None, (_meta(tags, "og:site_name") or _meta(tags, "og:title"))


def _download(url: str, folder: Path) -> Path:
    data, _ = projects_shots.open_url(url)
    extension = projects_shots.image_extension(data)
    if not extension:
        raise OSError("not an image")
    target = folder / f"{hashlib.sha256(url.encode()).hexdigest()[:12]}.{extension}"
    target.write_bytes(data)
    return target


def look(path: Path) -> dict:
    """Size, and why the picture cannot go up as it is (None: it can)"""
    from PIL import Image  # setup 뒤에만 있음
    with Image.open(path) as picture:
        width, height = picture.size
        histogram = picture.convert("L").histogram()
    why = None
    if max(histogram) > BLANK_SHARE * width * height:
        why = "blank"
    elif width < MINIMUM_WIDTH:
        why = "too small"
    elif abs(width / height / (WIDTH / HEIGHT) - 1) > CUT_TOLERANCE:
        why = "would be cut in LinkedIn's wide frame"
    return {"width": width, "height": height, "problem": why}


def product_name(card: dict, page_name: str = "") -> str:
    """제품 이름: 입력 > 제목 속 페이지 이름 > 제목의 마지막 `|` 뒤 > 제목"""
    if card.get("name"):
        return card["name"]
    if page_name and page_name in card["title"]:
        return page_name
    return card["title"].rsplit("|", 1)[-1].strip()


def _line(card: dict) -> str:
    """한 줄 설명: 입력 line, 없으면 설명의 첫 문장"""
    return card.get("line") or re.split(r"(?<=[.!?。])\s|\n", card.get("description", "").strip())[0]


def _colours(path: Path) -> tuple[str, str]:
    """앱 화면의 대표 색으로 만든 어두운 배경 2색 (흰 글자가 읽히는 밝기)"""
    from PIL import Image
    with Image.open(path) as picture:
        small = picture.convert("RGB").resize((64, 64)).quantize(6).convert("RGB")
        counted = sorted(small.getcolors(64 * 64), reverse=True)
    vivid = [c for _, c in counted if max(c) - min(c) > 40] or [c for _, c in counted]
    brightest = max(1, max(vivid[0]))
    shade = lambda level: "#%02x%02x%02x" % tuple(int(v * level / brightest) for v in vivid[0])
    return shade(150), shade(80)


def compose(screen: Path | None, name: str, line: str, target: Path) -> None:
    """Name and one line large on the left; the real screen large on the right, else a drawn motif (no invented screen)"""
    first, second = _colours(screen) if screen else ("#0a66c2", "#06325f")
    if screen:
        with_screen = look(screen)
        is_wide = with_screen["width"] > with_screen["height"]
        # 세로 화면은 위쪽부터 아래로 흘러나가게, 가로 화면은 왼쪽 위부터 오른쪽으로 흘러나가게
        box = "left:520px;top:96px;width:680px;height:531px;border-radius:24px 0 0 0" if is_wide \
            else "left:592px;top:64px;width:544px;height:563px;border-radius:40px 40px 0 0"
        art = f'<img style="{box}" src="{banner.image_data_uri(str(screen))}">'
        column = 392 if is_wide else 464
    else:
        rings = "".join(f'<circle cx="300" cy="300" r="{r}" fill="#fff" opacity="{a}"/>' for r, a in ((270, .08), (195, .1), (120, .16)))
        art = (f'<svg style="position:absolute;left:600px;top:14px" width="600" height="600">{rings}'
               f'<text x="300" y="360" text-anchor="middle" font-size="170" font-weight="800" fill="#fff">{html.escape(name[:1])}</text></svg>')
        column = 500
    page = f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;width:{WIDTH}px;height:{HEIGHT}px;overflow:hidden}}
body{{position:relative;background:linear-gradient(135deg,{first},{second});font-family:'Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#fff}}
#text{{position:absolute;left:64px;top:64px;bottom:64px;width:{column}px;display:flex;flex-direction:column;justify-content:center;gap:28px;word-break:keep-all;overflow-wrap:anywhere}}
h1{{font-size:104px;line-height:1.15;margin:0;font-weight:800}}
p{{font-size:50px;line-height:1.3;margin:0;font-weight:600;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}
img{{position:absolute;object-fit:cover;object-position:left top;box-shadow:0 24px 60px rgba(0,0,0,.45)}}
</style>{art}<div id="text"><h1>{html.escape(name)}</h1><p>{html.escape(line)}</p></div><script>
// 이름은 2줄 안, 낱말이 중간에서 끊기지 않는 크기까지 줄임 (최소: 높이의 1/8)
const h = document.querySelector('h1');
// 붙임표가 든 이름(gbrain-dock)도 한 덩어리
h.replaceChildren(...h.textContent.split(' ').flatMap((word, at) => {{
  const part = document.createElement('span'); part.style.whiteSpace = 'nowrap'; part.textContent = word;
  return at ? [' ', part] : [part];
}}));
h.style.overflowWrap = 'normal';
for (let size = 104; size > 80 && (h.scrollWidth > h.clientWidth || h.clientHeight > size * 2.5); size -= 4) h.style.fontSize = (size - 4) + 'px';
// 최소 크기에서도 넘치면 그때만 끊기 허용
if (h.scrollWidth > h.clientWidth) h.querySelectorAll('span').forEach((part) => part.style.whiteSpace = 'normal');
h.style.overflowWrap = 'anywhere';
</script>"""
    work = Path(tempfile.mkdtemp(prefix="pro-linkku-featured-"))
    try:
        source = work / "card.html"
        source.write_text(page, encoding="utf-8")
        banner.chrome_run([f"--window-size={WIDTH},{HEIGHT}", f"--virtual-time-budget={banner.MEASURE_BUDGET_MILLISECONDS}",
                           f"--screenshot={target}", source.as_uri()], work / "profile")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def candidates(card: dict, language: str, folder: Path) -> tuple[list[dict], str]:
    """[{source, file, width, height, problem}] in the order of preference, and the page's own product name"""
    found, page_name = [], ""

    def add(source: str, path: Path) -> None:
        try:
            found.append({"source": source, "file": str(path), **look(path)})
        except OSError:
            found.append({"source": source, "file": str(path), "problem": "not readable"})

    if card.get("picture"):
        add("given", Path(card["picture"]).expanduser())
    link = card.get("link", "")
    if link:
        try:
            address, page_name = share_picture(link, language)
            if address:
                add("share_picture", _download(address, folder))
        except (OSError, ValueError) as error:
            found.append({"source": "share_picture", "file": None, "problem": str(error)[:120]})
    # 앱·사이트 화면은 공유 그림이 없을 때만
    if link and not any(row["source"] in ("given", "share_picture") and row.get("file") and row["problem"] not in ("blank", "not readable") for row in found):
        is_store = projects_shots.APPLE_HOST in link or projects_shots.PLAY_HOST in link
        project = {"name": hashlib.sha256(link.encode()).hexdigest()[:8], "links": [{"url": link, "is_live": True, "is_store": is_store}]}
        taken, _ = projects_shots.shots_of(project, folder, {}, False)
        for row in taken[:4]:
            add("app_screen" if row["kind"].startswith("store") else "site_capture", folder / row["file"])
    return found, page_name


def card_picture(card: dict, language: str, folder: Path) -> dict:
    """One finished 1200x627 picture for the card, how it was made, and what was dropped"""
    folder.mkdir(parents=True, exist_ok=True)
    found, page_name = candidates(card, language, folder)
    target = folder / f"card_{hashlib.sha256((card.get('link', '') + card['title']).encode()).hexdigest()[:12]}.png"
    usable = [row for row in found if not row["problem"]]
    # 직접 고른 그림은 잘리는 모양이어도 통째로 얹어 씀
    screen = next((row for row in found if row["source"] == "given" and row["problem"] not in ("blank", "not readable")), None)
    if usable and (not screen or not screen["problem"]):
        shutil.copyfile(usable[0]["file"], target)
        made = usable[0]["source"]
    else:
        screen = screen or next((row for row in found if row.get("file") and row["problem"] not in ("blank", "not readable")), None)
        compose(Path(screen["file"]) if screen else None, product_name(card, page_name), _line(card), target)
        made = f"composed from {screen['source']}" if screen else "composed from the name only"
    return {"picture": str(target), "made": made, "page_name": page_name,
            "dropped": [{"source": row["source"], "why": row["problem"]} for row in found if row["problem"]]}

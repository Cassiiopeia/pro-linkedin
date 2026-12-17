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
    return _tags(body.decode("utf-8", "replace")), final


def _meta(tags: list[dict], name: str) -> str:
    return next((t.get("content", "") for t in tags if name in (t.get("property"), t.get("name"))), "")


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
    picture = _meta(tags, "og:image")
    return (urljoin(final, picture) if picture else None), (_meta(tags, "og:site_name") or _meta(tags, "og:title"))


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


def _colours(path: Path) -> tuple[str, str]:
    """앱 화면의 대표 색 2개 (배경 그라데이션)"""
    from PIL import Image
    with Image.open(path) as picture:
        small = picture.convert("RGB").resize((64, 64)).quantize(6).convert("RGB")
        counted = sorted(small.getcolors(64 * 64), reverse=True)
    vivid = [c for _, c in counted if max(c) - min(c) > 40] or [c for _, c in counted]
    dark = tuple(int(v * 0.55) for v in vivid[0])
    return "#%02x%02x%02x" % vivid[0], "#%02x%02x%02x" % dark


def compose(screen: Path | None, name: str, target: Path) -> None:
    """The real screen, whole, beside the product's name; without a screen the name alone (nothing invented)"""
    first, second = _colours(screen) if screen else ("#0a66c2", "#06325f")
    shown = f'<img src="{banner.image_data_uri(str(screen))}">' if screen else ""
    page = f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;width:{WIDTH}px;height:{HEIGHT}px;overflow:hidden}}
body{{display:flex;align-items:center;justify-content:center;gap:56px;background:linear-gradient(135deg,{first},{second});
font-family:'Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#fff}}
h1{{font-size:64px;margin:0;max-width:{420 if screen else 1000}px;word-break:keep-all;text-align:{'left' if screen else 'center'};text-shadow:0 2px 12px rgba(0,0,0,.45)}}
img{{max-width:640px;max-height:{HEIGHT - 80}px;border-radius:24px;box-shadow:0 18px 48px rgba(0,0,0,.4)}}
</style><h1>{html.escape(name)}</h1>{shown}"""
    work = Path(tempfile.mkdtemp(prefix="pro-linkedin-featured-"))
    try:
        source = work / "card.html"
        source.write_text(page, encoding="utf-8")
        banner.chrome_run([f"--window-size={WIDTH},{HEIGHT}", f"--screenshot={target}", source.as_uri()], work / "profile")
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
        compose(Path(screen["file"]) if screen else None, card["title"], target)
        made = f"composed from {screen['source']}" if screen else "composed from the name only"
    return {"picture": str(target), "made": made, "page_name": page_name,
            "dropped": [{"source": row["source"], "why": row["problem"]} for row in found if row["problem"]]}

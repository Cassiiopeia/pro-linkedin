"""Compare the published post, read from its own page, with the approved draft"""
from __future__ import annotations

import re

URL_PATTERN = re.compile(r"https?://\S+")
RATIO_TOLERANCE = 0.02


def _squeeze(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _is_text_there(wanted: str, shown: str) -> bool:
    """Every part between links, in order (LinkedIn rewrites the links themselves)"""
    shown, start = _squeeze(shown).replace("hashtag#", "#"), 0  # (글 화면은 해시태그 앞에 "hashtag" 를 읽어 줌)
    for part in filter(None, (_squeeze(part) for part in URL_PATTERN.split(wanted))):
        found = shown.find(part, start)
        if found < 0:
            return False
        start = found + len(part)
    return True


def _order(files: list, sizes: list) -> str:
    """Shapes of the tiles the page shows against the files; same shapes everywhere say nothing about order"""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return "not_checked"
    ratios = []
    for name in files:
        with Image.open(name) as picture:
            width, height = ImageOps.exif_transpose(picture).size
        ratios.append(width / height)
    shown = [width / height for width, height in sizes if height]
    is_same = lambda a, b: abs(a - b) <= RATIO_TOLERANCE * b
    if not shown or len(shown) > len(ratios):
        return "not_checked"
    if not all(is_same(a, b) for a, b in zip(shown, ratios)):
        return "differs"
    is_telling = any(not is_same(a, shown[0]) for a in shown)
    return "first_tiles_match" if is_telling else "not_checked"


def compare(draft: dict, seen: dict) -> dict:
    if draft.get("video"):
        return {"text": "same" if _is_text_there(draft["values"].get("text", ""), seen["text"]) else "differs",
                "video": "seen" if seen.get("videos") else "not_seen",
                "audience": {"value": draft["values"].get("visibility"), "checked": "set and read back before the press"}}
    files = draft.get("images") or ([draft["image"]] if draft.get("image") else [])
    return {"text": "same" if _is_text_there(draft["values"].get("text", ""), seen["text"]) else "differs",
            "pictures": {"wanted": len(files), "shown": seen["pictures"]},
            "order": _order(files, seen["sizes"]) if files else "no_pictures",
            "audience": {"value": draft["values"].get("visibility"), "checked": "set and read back before the press"}}

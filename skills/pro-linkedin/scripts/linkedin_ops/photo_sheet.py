"""Numbered sheet of the user's photo candidates, and "3,1,5" > the picture list of a post"""
from __future__ import annotations

import hashlib
import html
import shutil
import tempfile
from pathlib import Path

from linkedin_ops import banner, store

SHEET_WIDTH = 1080   # phone screen at 2x, two columns
CELL_SIZE = 540
MAXIMUM_PHOTOS = 40
PICTURE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp")


def _folder() -> Path:
    return store.work_folder() / "photo-sheet"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def page_html(files: list[Path]) -> str:
    """Whole pictures (never cropped), a large number on each"""
    cells = "".join(f'<figure><img src="{banner.image_data_uri(str(path))}"><b>{number}</b></figure>'
                    for number, path in enumerate(files, 1))
    return f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;width:{SHEET_WIDTH}px;background:#fff;display:flex;flex-wrap:wrap;font-family:Arial,sans-serif}}
figure{{margin:0;width:{CELL_SIZE}px;height:{CELL_SIZE}px;position:relative;box-sizing:border-box;border:6px solid #fff;background:#1d1d1d}}
img{{width:100%;height:100%;object-fit:contain}}
b{{position:absolute;left:0;top:0;min-width:120px;padding:4px 16px;font-size:88px;line-height:1.2;text-align:center;background:#fff;color:#000;border-radius:0 0 24px 0}}
</style>{cells}"""


def make_sheet(files: list[Path], target: Path) -> None:
    height = CELL_SIZE * ((len(files) + 1) // 2)
    work = Path(tempfile.mkdtemp(prefix="pro-linkedin-sheet-"))
    try:
        source = work / "sheet.html"
        source.write_text(page_html(files), encoding="utf-8")
        banner.chrome_run([f"--window-size={SHEET_WIDTH},{height}", f"--virtual-time-budget={banner.MEASURE_BUDGET_MILLISECONDS}",
                           f"--screenshot={target}", source.as_uri()], work / "profile")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def command(args) -> dict:
    """photos FILE... : one numbered sheet and the list number > file"""
    files = [Path(name).expanduser().resolve() for name in args.files]
    refused = [str(p) for p in files if not p.is_file() or p.suffix.lower() not in PICTURE_SUFFIXES]
    if refused or len(files) > MAXIMUM_PHOTOS:
        problem = f"at most {MAXIMUM_PHOTOS} pictures" if not refused else \
            "not a png, jpg, gif or webp file: " + ", ".join(refused)
        return {"ok": False, "code": "bad_input", "error": problem, "next": "give picture files (convert HEIC to jpg first)"}
    _folder().mkdir(parents=True, exist_ok=True)
    sheet = _folder() / "sheet.png"
    make_sheet(files, sheet)
    store.write_json(_folder() / "list.json", [{"file": str(p), "hash": _digest(p)} for p in files])
    return {"ok": True, "picture": str(sheet), "list": {str(n): str(p) for n, p in enumerate(files, 1)},
            "summary": f"{len(files)} pictures numbered; nothing was sent",
            "next": 'attach the picture to the chat and ask which numbers in what order (references/actions.md); then in the post input: "pick": "3,1,5"'}


def with_picked(values: dict) -> tuple[dict, str | None]:
    """post input with "pick" > the same input with "images", or why not"""
    if "pick" not in values:
        return values, None
    if values.get("image") or values.get("images"):
        return values, "give pick or image/images, not both"
    listed = store.read_json(_folder() / "list.json", [])
    try:
        numbers = [int(part) for part in str(values["pick"]).replace(" ", "").split(",")]
        chosen = [listed[n - 1] for n in numbers if n >= 1]
    except (ValueError, IndexError):
        chosen, numbers = [], [0]
    if len(chosen) != len(numbers) or len(set(numbers)) != len(numbers):
        return values, f"pick takes different numbers from 1 to {len(listed)} of the last sheet, e.g. \"3,1,5\""
    for item in chosen:
        path = Path(item["file"])
        if not path.is_file() or _digest(path) != item["hash"]:
            return values, f"the file changed since the sheet: {item['file']}; make the sheet again"
    rest = {name: value for name, value in values.items() if name != "pick"}
    return {**rest, "images": [item["file"] for item in chosen]}, None

"""Certificate photo > award draft: prepare the image (rotate, crop, mask private parts, size), show fields for one yes"""
from __future__ import annotations

import json
from pathlib import Path

from linkedin_ops import paths

MAX_SIDE_PIXELS = 1600  # longest side of the prepared image
JPEG_QUALITY = 88
MASK_COLOR = (0, 0, 0)
BOX_PARTS = 4  # x, y, width, height as fractions 0..1 of the (rotated, cropped) image


def _parse_box(text: str) -> tuple[float, float, float, float]:
    """'x,y,w,h' as fractions 0..1 > tuple; anything else is refused so a mask can never silently miss"""
    try:
        parts = [float(part) for part in text.split(",")]
    except ValueError as error:
        raise ValueError(f"box {text!r} must be four numbers x,y,w,h between 0 and 1") from error
    if len(parts) != BOX_PARTS or not all(0 <= value <= 1 for value in parts) or parts[0] + parts[2] > 1.001 or parts[1] + parts[3] > 1.001:
        raise ValueError(f"box {text!r} must be four numbers x,y,w,h between 0 and 1 and stay inside the image")
    return tuple(parts)  # type: ignore[return-value]


def prepare_image(source: Path, target: Path, rotate: int, crop: str | None, masks: list[str]) -> dict:
    """Original stays untouched: EXIF turn > extra rotation > crop > mask boxes > shrink > JPEG without metadata"""
    from PIL import Image, ImageDraw, ImageOps
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
    if rotate % 90:
        raise ValueError("rotate must be 0, 90, 180 or 270")
    if rotate:
        image = image.rotate(-rotate, expand=True)
    if crop:
        x, y, w, h = _parse_box(crop)
        image = image.crop((round(x * image.width), round(y * image.height), round((x + w) * image.width), round((y + h) * image.height)))
    draw = ImageDraw.Draw(image)
    for text in masks:
        x, y, w, h = _parse_box(text)
        draw.rectangle((round(x * image.width), round(y * image.height), round((x + w) * image.width) - 1,
                        round((y + h) * image.height) - 1), fill=MASK_COLOR)
    image.thumbnail((MAX_SIDE_PIXELS, MAX_SIDE_PIXELS))
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, "JPEG", quality=JPEG_QUALITY)  # no EXIF is written: location and device data are dropped
    return {"width": image.width, "height": image.height, "masked_boxes": len(masks)}


def command(args) -> dict:
    """award-photo: prepared image + award fields (confirm) > the user's one yes > `prepare award-add`; touches no website"""
    source = Path(args.image).expanduser()
    if not source.is_file():
        return {"ok": False, "code": "bad_input", "error": f"image not found: {source.name}", "next": None}
    if not args.title or not args.title.strip():
        return {"ok": False, "code": "bad_input", "error": "title is required: read it from the certificate", "next": None}
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        return {"ok": False, "code": "setup_needed", "error": "Pillow is not installed for pro-linkedin", "next": "setup"}
    target = paths.work_dir("prepared") / f"{source.stem}-award.jpg"
    try:
        facts = prepare_image(source, target, args.rotate, args.crop, args.mask or [])
    except (ValueError, OSError) as error:
        return {"ok": False, "code": "bad_input", "error": str(error)[:200], "next": None}
    fields = {"title": args.title.strip(), "issuer": args.issuer, "month": args.month, "year": args.year,
              "description": args.description, "image": str(target), "media_title": args.title.strip()}
    fields = {key: value for key, value in fields.items() if value not in (None, "")}
    return {"ok": True, "code": "ok", "summary": "image prepared; show the fields and the image once, then ask for one yes",
            "prepared_image": str(target), "picture_text": f"certificate photo: {args.title.strip()}", "original_untouched": str(source), **facts, "award": fields,
            "ask_user": "Add this award? title, issuer, date and the prepared image (private parts masked) are shown above.",
            "next": f"after the yes: {paths.cli_command()} prepare award-add --input -  (JSON: the award object)",
            "json": json.dumps(fields, ensure_ascii=False)}

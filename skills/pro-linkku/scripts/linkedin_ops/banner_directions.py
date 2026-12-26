"""banner directions: one spec > three different banners to choose from, each also shown with the round photo on it"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from linkedin_ops import banner

WHAT = {"A": "words on one calm colour, large, centre right", "B": "calm light ground, the photo carries the person",
        "C": "one or two rows of their own app screen under the words"}
SUGGESTED_BECAUSE = {"C": "because it shows what they made (their own screenshot)", "A": "because there is no screenshot and the words read largest",
                     "B": "because it is the one the words fit in"}
PHONE_SCALE_WIDTH = 375
DESKTOP_SHOWN_WIDTH = 1184
SHEET_WIDTH, SHEET_HEIGHT = 1224, 690
# 배너 좌표의 원 (중심 x, 중심 y, 지름)과 그 화면에서 보여 줄 높이: banner_rules.json의 사진 구역과 같은 자리
PHOTOS = {"desktop": ((208, 364, 320), 540), "narrow": ((439, 342, 676), 696), "phone": ((388, 346, 300), 520)}
# 본인 사진이 아닌 자리 표시 그림
SILHOUETTE = ('<svg viewBox="0 0 100 100" width="100%" height="100%"><rect width="100" height="100" fill="#c9d1dc"/>'
              '<circle cx="50" cy="40" r="19" fill="#8793a6"/><path d="M14 100C18 70 36 64 50 64S82 70 86 100Z" fill="#8793a6"/></svg>')


def _sheet(picture: Path, rules: dict) -> str:
    """The banner as a profile shows it: desktop window, narrow browser window, phone app"""
    crop = rules["phone_crop"]
    image = banner.image_data_uri(str(picture))

    def framed(view: str, label: str, left: int, width: int, shown: int) -> str:
        (x, y, size), height = PHOTOS[view]
        scale = shown / width
        photo = (f'<div style="position:absolute;left:{x - size // 2}px;top:{y - size // 2}px;width:{size}px;'
                 f'height:{size}px;border-radius:50%;border:8px solid #fff;box-sizing:border-box;overflow:hidden">{SILHOUETTE}</div>')
        return (f'<div style="display:inline-block;vertical-align:top;margin:0 16px 12px 0;font:13px sans-serif;color:#555">{label}'
                f'<div style="width:{shown}px;height:{int(height * scale)}px;overflow:hidden;background:#fff">'
                f'<div style="position:relative;width:{rules["width"]}px;height:{height}px;transform-origin:0 0;transform:scale({scale}) translateX({-left}px)">'
                f'<img src="{image}" width="{rules["width"]}" height="{rules["height"]}" style="display:block">{photo}</div></div></div>')

    return ('<!doctype html><meta charset="utf-8"><body style="margin:0;padding:20px;background:#f4f2ee">'
            + '<div>' + framed("desktop", "desktop", 0, rules["width"], DESKTOP_SHOWN_WIDTH) + '</div>'
            + framed("narrow", "narrow browser window", 0, rules["width"], PHONE_SCALE_WIDTH)
            + framed("phone", "phone app", crop["x"], crop["width"], PHONE_SCALE_WIDTH))


def _reason(result: dict, smallest: int | None) -> str:
    """Why one direction is not drawn, in words a person can act on"""
    failed = [check for check in result.get("checks", []) if not check["passed"]]
    if not failed:
        return result["summary"]
    if any(not check["name"].startswith("line_") for check in failed):
        return f"the words do not fit even at the smallest size ({smallest} px): use shorter words or fewer of them"
    return failed[0]["detail"]


def build(spec: dict, folder: str) -> dict:
    """Nothing is saved to LinkedIn: the person picks one of the answered files first"""
    rules = banner.load_rules()
    out = Path(folder).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    options, left_out = [], []
    # 지난 실행의 그림이 이번 선택지처럼 남지 않게: 이 명령이 만드는 이름만 지움
    for name in rules["directions"]:
        for stale in (out / f"banner-{name}.png", out / f"banner-{name}-preview.png"):
            stale.unlink(missing_ok=True)
    for name, direction in rules["directions"].items():
        if direction["template"] == "proof" and not spec.get("proof_image"):
            left_out.append(f"{name}: needs proof_image (the user's own screenshot)")
            continue
        made = {**spec, "template": direction["template"], "ground_color": direction["ground_color"]}
        if not direction.get("has_line"):
            made.pop("line", None)
        png = out / f"banner-{name}.png"
        result = banner.build(made, str(png), {**rules, **direction.get("rules", {})})
        if not result["ok"]:
            left_out.append(f"{name}: {_reason(result, direction.get('rules', {}).get('fit_min_font_size'))}")
            continue
        work = Path(tempfile.mkdtemp(prefix="pro-linkku-banner-"))
        try:
            page, preview = work / "sheet.html", out / f"banner-{name}-preview.png"
            page.write_text(_sheet(png, rules), encoding="utf-8")
            banner.chrome_run([f"--window-size={SHEET_WIDTH},{SHEET_HEIGHT}", f"--virtual-time-budget={banner.MEASURE_BUDGET_MILLISECONDS}",
                               f"--screenshot={preview}", page.as_uri()], work / "profile")
        finally:
            shutil.rmtree(work, ignore_errors=True)
        options.append({"name": name, "what": WHAT[name], "png": str(png), "preview": str(preview)})
    drawn = [option["name"] for option in options]
    suggested = next((name for name in ("C", "A") if name in drawn), drawn[0] if drawn else None)
    why = f"suggested: {suggested}, {SUGGESTED_BECAUSE[suggested]}" if suggested else ""
    # 빠진 선택지는 조용히 넘기지 않음: 요약에 까닭까지
    not_drawn = "".join(f"; not drawn, tell the person: {reason}" for reason in left_out)
    return {"ok": bool(options), "code": "ok" if options else "no_direction_fits", "options": options, "left_out": left_out,
            "suggested": suggested, "why_suggested": why,
            "summary": f"{len(options)} banner directions drawn; nothing is saved to LinkedIn" + (f"; {why}" if why else "") + not_drawn,
            "next": "show each preview and let the person pick one; after the pick and a yes: profile set with that banner-<name>.png"
                    if options else "shorten the text, then run it again"}

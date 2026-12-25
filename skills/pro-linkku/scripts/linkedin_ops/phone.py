"""For a person who only has a phone: which pictures to attach, and a masked look at the window"""
from __future__ import annotations

import os
import re
from pathlib import Path

from linkedin_ops import chrome, paths

PICTURE_SUFFIXES = (".png", ".jpg", ".jpeg")
# 결과 안에서 사람이 봐야 하는 그림 경로가 담기는 키
PICTURE_KEYS = ("png", "screenshot", "prepared_image", "picture_file")
ATTACH_NOTE = ("attach each file to the chat and say in words what is on it; never open it on this computer; "
               "if the chat cannot show files, say so and describe it instead")
# 가림 대상: 사진, QR(svg·canvas), 입력한 값
HIDDEN_ELEMENTS = "img, video, canvas, svg, input, textarea, select, [contenteditable=true]"
# 메일 주소, 4자리 이상 숫자(인증 코드·전화번호)
PRIVATE_TEXT = re.compile(r"@|\d{4,}")


def with_attachments(command: str, payload: dict) -> dict:
    """Add `attach` when the answer names picture files the person has to judge"""
    what = payload.get("picture_text") or f"picture from `{command}`"
    files = [payload[key] for key in PICTURE_KEYS if isinstance(payload.get(key), str)]
    files = [file for file in files if file.lower().endswith(PICTURE_SUFFIXES) and Path(file).is_file()]
    if not files:
        return payload
    return {**payload, "attach": [{"file": file, "what": what} for file in files], "attach_note": ATTACH_NOTE}


def shot(args) -> dict:
    """Masked picture of the present window: nothing is loaded or pressed"""
    if not chrome.endpoint():
        return {"ok": False, "code": "browser_not_open", "error": "no window is open", "next": "login"}
    target = Path(args.out) if args.out else paths.shots_dir() / "window.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    words = [word for word in os.environ.get("PRO_LINKKU_MASK", "").split(",") if word]
    with chrome.playwright_session() as playwright:
        # 로그인 팝업이 있으면 마지막에 열린 창
        page = chrome.connect(playwright).contexts[0].pages[-1]
        hidden = [page.locator(HIDDEN_ELEMENTS), page.get_by_text(PRIVATE_TEXT)]
        hidden += [page.get_by_text(word) for word in words]
        # 메시지 창은 늘, 피드 화면은 본문까지 가림 (다른 사람의 이름과 글)
        hidden.append(page.locator(".msg-overlay-container, [class*=msg-overlay], #msg-overlay, aside"))
        if "/feed" in page.url:
            hidden.append(page.locator("main"))
        masked_count = sum(locator.count() for locator in hidden)
        page.screenshot(path=str(target), mask=hidden, mask_color="#9aa0a6")
    covered = "private parts covered" if masked_count else "nothing was covered; do not say anything was hidden"
    return {"summary": "picture of the present window", "picture_file": str(target), "masked_count": masked_count,
            "picture_text": f"the browser window on the computer as it is now ({covered})",
            "next": "attach it and say in words what blocks; no password or code goes through the chat"}

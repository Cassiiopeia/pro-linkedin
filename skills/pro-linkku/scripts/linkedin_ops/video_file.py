"""Video for LinkedIn: check type and size before the upload > read length, size and first frame with the browser on this computer"""
from __future__ import annotations

from pathlib import Path

from linkedin_ops import chrome

# 링크드인 도움말 a564109 (2026-12-24 확인): PC에서 올라가는 형식과 파일 크기
UPLOAD_MAXIMUM_BYTES = 100 * 1024 * 1024
SUFFIXES = (".mp4", ".mov", ".webm", ".mkv")
HEADER_BYTES = 12
MATROSKA_HEADER = b"\x1a\x45\xdf\xa3"  # WEBM, MKV
MP4_BOXES = (b"ftyp", b"moov", b"mdat", b"wide", b"free")  # MP4, MOV: 5~8번째 바이트
LOAD_TIMEOUT_MILLISECONDS = 20_000
FRAME_LONGEST_SIDE = 960
# 첫 장면 준비까지 대기 > 길이와 크기, 읽지 못하면 null
READ_FACTS = """([video, timeout]) => new Promise(done => {
  const finish = () => done(video.videoWidth && Number.isFinite(video.duration)
    ? {seconds: video.duration, width: video.videoWidth, height: video.videoHeight} : null);
  if (video.error) return done(null);
  if (video.readyState >= 2) return finish();
  video.addEventListener('loadeddata', finish, {once: true});
  video.addEventListener('error', () => done(null), {once: true});
  setTimeout(() => done(null), timeout);
})"""


class VideoError(ValueError):
    pass


def is_video(path: Path) -> bool:
    return path.suffix.lower() in SUFFIXES


def _check_file(source: Path) -> None:
    size = source.stat().st_size
    if size > UPLOAD_MAXIMUM_BYTES:
        raise VideoError(f"{source.name} is {size / 1024 / 1024:.0f} MB; LinkedIn takes up to 100 MB: make it shorter or smaller")
    with source.open("rb") as file:
        header = file.read(HEADER_BYTES)
    if not (header.startswith(MATROSKA_HEADER) or header[4:8] in MP4_BOXES):
        raise VideoError(f"{source.name} is not a video file; use MP4, MOV, WEBM or MKV")


def read_facts(source: Path, frame: Path) -> dict:
    """Video file > {seconds, width, height, bytes}, first frame saved as JPEG at `frame`; nothing leaves this computer"""
    from playwright.sync_api import sync_playwright
    _check_file(source)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chrome.executable(), headless=True)
        try:
            page = browser.new_page()
            # 파일 주소의 빈 화면에서 열어야 다른 파일을 읽을 수 있음
            page.goto(source.parent.resolve().as_uri())
            page.set_content("<style>body{margin:0}video{display:block}</style><video muted preload=auto></video>")
            video = page.locator("video")
            video.evaluate("(video, address) => { video.src = address; }", source.resolve().as_uri())
            facts = page.evaluate(READ_FACTS, [video.element_handle(), LOAD_TIMEOUT_MILLISECONDS])
            if not facts:
                raise VideoError(f"{source.name} cannot be opened on this computer; export it as MP4 (H.264) and send it again")
            scale = min(1, FRAME_LONGEST_SIDE / max(facts["width"], facts["height"]))
            width, height = round(facts["width"] * scale), round(facts["height"] * scale)
            page.set_viewport_size({"width": width, "height": height})
            video.evaluate("(video, [width, height]) => { video.style.width = width + 'px'; video.style.height = height + 'px'; }",
                           [width, height])
            video.screenshot(path=str(frame), type="jpeg", quality=85)
        finally:
            browser.close()
    return {**facts, "seconds": round(facts["seconds"], 1), "bytes": source.stat().st_size}


def describe(name: str, facts: dict) -> str:
    """Preview line: file name, length, size"""
    minutes, seconds = divmod(round(facts["seconds"]), 60)
    return f"{name}, {minutes}:{seconds:02d}, {facts['bytes'] / 1024 / 1024:.1f} MB, {facts['width']}x{facts['height']}"

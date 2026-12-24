"""projects shots: real store screenshots and live site captures of the user's public projects
Per project (public only): App Store lookup > images, Play page > images, homepage > headless browser capture; nothing generated"""
from __future__ import annotations

import ipaddress
import json
import re
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from linkedin_ops import banner, chrome
from linkedin_ops.projects_store_ids import APPLE_LOOKUP_URL

APPLE_HOST = "apps.apple.com"
PLAY_HOST = "play.google.com"
# 스토어 화면 그림 = 주소 뒤에 붙은 크기(=w526-h296)가 있는 것만 (앱 아이콘·리뷰 사진은 제외)
PLAY_IMAGE_PATTERN = re.compile(r"(https://play-lh\.googleusercontent\.com/[A-Za-z0-9_\-]{20,})=w(\d+)-h(\d+)")
APPLE_ORIGINAL_SIZE = "4000x4000bb.png"  # 스토어가 가진 원본 크기 그대로 (늘리거나 자르지 않음)
MAXIMUM_STORE_IMAGES = 8
MINIMUM_PLAY_WIDTH = 300
SQUARE_TOLERANCE = 0.1
MAXIMUM_IMAGE_BYTES = 8_000_000
REQUEST_TIMEOUT_SECONDS = 15
CAPTURE_TIMEOUT_SECONDS = 60
# 화면 이름 > (창 너비, 창 높이, 배율, 모바일 UA 여부)
SITE_VIEWS = {"desktop": (1280, 800, 1, False), "phone": (390, 844, 2, True)}
PHONE_USER_AGENT = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"
MAGIC = {b"\x89PNG": "png", b"\xff\xd8\xff": "jpg", b"RIFF": "webp"}


def resolved_addresses(host: str, port: int) -> list[str]:
    return [info[4][0] for info in socket.getaddrinfo(host, port)]


def folder_name_of(project_name: str) -> str:
    """프로젝트 이름 > 폴더 이름 (경로 구분자, 상위 폴더 이동 차단)"""
    return re.sub(r"[^\w.\-]+", "_", project_name).strip("._") or "project"


def pinned_host_rule(url: str) -> str:
    """검사한 주소로 브라우저 접속 고정 (검사 뒤 DNS 응답이 내부망으로 바뀌는 것 차단)"""
    parts = urlsplit(url)
    address = resolved_addresses(parts.hostname, parts.port or 443)[0]
    return f"--host-resolver-rules=MAP {parts.hostname} {f'[{address}]' if ':' in address else address}"


def refusal_reason(url: str) -> str | None:
    """Why the address is not captured: not http(s), no host, or it points into a private network"""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return "not a web address"
    try:
        addresses = resolved_addresses(parts.hostname, parts.port or 443)
    except OSError:
        return "address does not resolve"
    if any(not ipaddress.ip_address(a).is_global for a in addresses):
        return "private or local network address"
    return None


class PublicOnlyRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if refusal_reason(newurl):
            raise OSError(f"redirect to a refused address: {refusal_reason(newurl)}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def open_url(url: str, limit: int = MAXIMUM_IMAGE_BYTES) -> tuple[bytes, str]:
    """Body (at most limit bytes) and the final address, after checking every redirect"""
    reason = refusal_reason(url)
    if reason:
        raise OSError(reason)
    opener = urllib.request.build_opener(PublicOnlyRedirects)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 pro-linkku shots"})
    with opener.open(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        return response.read(limit), response.geturl()


def pixel_size(data: bytes) -> tuple[int | None, int | None]:
    """Width and height read from the file header (PNG, JPEG); None when unknown"""
    if data[:4] == b"\x89PNG":
        return struct.unpack(">II", data[16:24])
    if data[:3] == b"\xff\xd8\xff":
        index = 2
        while index + 9 < len(data):
            marker, length = data[index + 1], struct.unpack(">H", data[index + 2:index + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                height, width = struct.unpack(">HH", data[index + 5:index + 9])
                return width, height
            index += 2 + length
    return None, None


def image_extension(data: bytes) -> str | None:
    return next((name for magic, name in MAGIC.items() if data.startswith(magic)), None)


def store_image_urls(url: str) -> list[tuple[str, str]]:
    """(biggest address, address as listed) of the screenshots a public store page offers: Apple lookup by app id, Play images in the page"""
    if APPLE_HOST in url:
        found = re.search(r"/id(\d+)", url)
        if not found:
            raise OSError("no app id in the store link")
        country = (urlsplit(url).path.strip("/").split("/") or ["us"])[0]
        body, _ = open_url(f"{APPLE_LOOKUP_URL}?id={found.group(1)}&country={country if len(country) == 2 else 'us'}", 2_000_000)
        results = json.loads(body).get("results") or []
        listed = ((results[0].get("screenshotUrls") or []) + (results[0].get("ipadScreenshotUrls") or []))[:MAXIMUM_STORE_IMAGES] if results else []
        return [(re.sub(r"/\d+x\d+bb\.\w+$", "/" + APPLE_ORIGINAL_SIZE, image), image) for image in listed]
    body, _ = open_url(url, 3_000_000)
    found = {base: (width, height) for base, width, height in PLAY_IMAGE_PATTERN.findall(body.decode("utf-8", "replace"))
             if abs(int(width) / int(height) - 1) > 0.1 and int(width) >= MINIMUM_PLAY_WIDTH}  # square or tiny = app icon, avatar
    return [(f"{base}=w{int(width) * 2}-h{int(height) * 2}", f"{base}=w{width}-h{height}") for base, (width, height) in list(found.items())[:MAXIMUM_STORE_IMAGES]]


def capture_site(url: str, view: str, target: Path) -> tuple[int | None, int | None]:
    """One real screenshot of the page with a throw-away headless browser (no profile, no cookies, no sign-in)"""
    width, height, scale, is_phone = SITE_VIEWS[view]
    with tempfile.TemporaryDirectory() as profile:
        # 로그인 없는 일회용 프로필: OS 키체인을 쓰지 않음 (HOME 이 다르면 macOS 에서 키체인을 못 찾아 멈춤)
        command = [chrome.executable(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
                   "--no-first-run", "--use-mock-keychain", f"--window-size={width},{height}", f"--force-device-scale-factor={scale}",
                   "--virtual-time-budget=8000", banner.absolute_screenshot(f"--screenshot={target}"), pinned_host_rule(url)]
        if is_phone:
            command.append(f"--user-agent={PHONE_USER_AGENT}")
        subprocess.run([*command, url], capture_output=True, timeout=CAPTURE_TIMEOUT_SECONDS, check=False)
    if not target.exists() or target.stat().st_size < 500:
        raise OSError("the browser produced no picture")
    return pixel_size(target.read_bytes())


def shots_of(project: dict, folder: Path, known: dict, is_fresh: bool) -> tuple[list[dict], list[dict]]:
    """Pictures and refusals of one project; a source already saved is not fetched again"""
    taken, refused = [], []
    name = project["name"]
    target_folder = folder / "shots" / folder_name_of(name)
    for link in project.get("links", []):
        url, is_store = link["url"], link.get("is_store")
        if not link.get("is_live"):
            refused.append({"project": name, "url": url, "reason": "link is not live"})
            continue
        try:
            if is_store and (APPLE_HOST in url or PLAY_HOST in url):
                kind, sources = ("store_apple" if APPLE_HOST in url else "store_play"), [("image", *pair) for pair in store_image_urls(url)]
            elif not is_store:
                _, final = open_url(url, 1)  # follows and checks redirects: the browser gets the final public address
                kind, sources = "site", [("site", final, view) for view in SITE_VIEWS]
            else:
                refused.append({"project": name, "url": url, "reason": "store without screenshots (only App Store and Google Play)"})
                continue
            target_folder.mkdir(parents=True, exist_ok=True)
            for number, source in enumerate(sources, 1):
                source_kind, source_url, source_extra = source
                source_key = f"{source_url}#{source_extra}" if source_kind == "site" else source_extra  # 저장소 그림은 목록 주소가 열쇠
                old = known.get(source_key)
                if old and not is_fresh and (folder / old["file"]).exists():
                    taken.append(old)
                    continue
                if source_kind == "site":
                    path = target_folder / f"{kind}_{source_extra}.png"
                    width, height = capture_site(source_url, source_extra, path)
                else:
                    try:
                        data, _ = open_url(source_url)
                    except OSError:  # 큰 크기를 못 받으면 목록에 있던 주소로
                        data, _ = open_url(source_extra)
                    extension = image_extension(data)
                    if not extension:
                        refused.append({"project": name, "url": source_extra, "reason": "not an image"})
                        continue
                    width, height = pixel_size(data)
                    if width and height and abs(width / height - 1) <= SQUARE_TOLERANCE:  # 정사각형 = 아이콘·홍보 그림, 화면 아님
                        refused.append({"project": name, "url": source_extra, "reason": "square picture, not a screenshot"})
                        continue
                    path = target_folder / f"{kind}_{number:02d}.{extension}"
                    path.write_bytes(data)
                taken.append({"project": name, "kind": kind, "source_url": source_key, "file": path.relative_to(folder).as_posix(),
                              "width": width, "height": height, "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            refused.append({"project": name, "url": url, "reason": str(error)[:160]})
    return taken, refused


def shots(scan_file: str, out: str, only: str | None = None, is_fresh: bool = False) -> dict:
    """Pictures for every public project of a scan; private ones are skipped, a failed page never stops the rest"""
    projects = json.loads(Path(scan_file).expanduser().read_text(encoding="utf-8"))["projects"]
    folder = Path(out).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    result_file = folder / "shots.json"
    previous = json.loads(result_file.read_text(encoding="utf-8")) if result_file.exists() else {"items": []}
    known = {item["source_url"]: item for item in previous["items"]}
    items, refused, skipped_private = [], [], []
    for project in projects:
        if only and only.lower() not in (project["name"].lower(), project["full_name"].lower()):
            items += [item for item in previous["items"] if item["project"] == project["name"]]  # untouched projects keep their pictures
            continue
        if project.get("needs_ok"):
            skipped_private.append(project["name"])
            continue
        taken, left = shots_of(project, folder, known, is_fresh)
        items, refused = items + taken, refused + left
    result_file.write_text(json.dumps({"items": items, "refused": refused, "skipped_private": skipped_private}, ensure_ascii=False, indent=1),
                           encoding="utf-8")
    return {"ok": True, "path": str(result_file), "pictures": len(items), "refused": len(refused), "skipped_private": len(skipped_private),
            "summary": f"{len(items)} real pictures, {len(refused)} refused or failed, {len(skipped_private)} private projects skipped",
            "next": "show the files to the user; use them as they are, never redraw them"}

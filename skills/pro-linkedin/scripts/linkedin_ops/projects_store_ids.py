"""Store apps found by package id: ids in the repository's build files > public Google Play page, App Store lookup by bundle id"""
from __future__ import annotations

import base64
import json
import os
import re
import time
import urllib.error
import urllib.request
from urllib.parse import quote

PLAY_DETAILS_URL = "https://play.google.com/store/apps/details?id="
APPLE_LOOKUP_URL = os.environ.get("PRO_LINKEDIN_ITUNES_LOOKUP", "https://itunes.apple.com/lookup")
PROBE_TIMEOUT_SECONDS = 8
MAXIMUM_PAGE_BYTES = 2_500_000  # Play 상세 페이지는 제목이 1MB 뒤에 있음
BUILD_FILES_PER_PROJECT = 5
MAXIMUM_IDS_PER_PROJECT = 3
BUILD_FILE_DEPTH = 4
# 예시·시험·개발용 아이디 (스토어에 같은 이름이 있어도 공개 앱으로 보지 않음)
PLACEHOLDER_ID = re.compile(r"^com\.example\.|^com\.yourcompany\.|\.(dev|devtest|debug|staging|stage|stg|qa|tests?|runnertests|beta|alpha|internal|local|widget|extension)$",
                            re.IGNORECASE)
PRE_REGISTRATION_WORDS = ("Pre-register", "사전 등록")
CACHE_HOURS = 24
RETRY_LATER_STATUSES = (0, 429, 500, 502, 503, 504)  # 스토어가 답을 못 줌 = 확인 못 함
ANDROID_ID = re.compile(r"applicationId\s*=?\s*[\"']([\w.]+)[\"']")
# 파일 이름 > [(구분: android 또는 ios, 아이디를 뽑는 패턴)]
ID_PATTERNS = {
    "build.gradle": [("android", ANDROID_ID)],
    "build.gradle.kts": [("android", ANDROID_ID)],
    "app.json": [("android", re.compile(r"\"package\"\s*:\s*\"([\w.]+)\"")), ("ios", re.compile(r"\"bundleIdentifier\"\s*:\s*\"([\w.]+)\""))],
    "project.pbxproj": [("ios", re.compile(r"PRODUCT_BUNDLE_IDENTIFIER\s*=\s*\"?([\w.]+)\"?;"))],
}


# 앱 이름 파일 > 표시 이름을 뽑는 패턴 (번역 파일 포함: values-ko/strings.xml, ko.lproj/InfoPlist.strings)
NAME_FILES_PER_PROJECT = 8
NAME_FILE_DEPTH = 9
DISPLAY_NAME_PATTERNS = {
    "strings.xml": [re.compile(r"<string\s+name=\"app_name\"[^>]*>([^<]+)</string>")],
    "AndroidManifest.xml": [re.compile(r"android:label=\"([^\"@$][^\"]*)\"")],
    "Info.plist": [re.compile(r"<key>CFBundle(?:DisplayName|Name)</key>\s*<string>([^<$]+)</string>")],
    "InfoPlist.strings": [re.compile(r"CFBundle(?:DisplayName|Name)\s*=\s*\"([^\"]+)\"")],
    "app.json": [re.compile(r"\"name\"\s*:\s*\"([^\"]+)\"")],
}


def build_file_paths(paths: list[str]) -> list[str]:
    found = [p for p in paths if p.rsplit("/", 1)[-1] in ID_PATTERNS and p.count("/") < BUILD_FILE_DEPTH
             and "node_modules/" not in p and "Pods/" not in p]
    return sorted(found, key=lambda p: p.count("/"))[:BUILD_FILES_PER_PROJECT]


def package_ids(client, full_name: str, paths: list[str]) -> dict[str, list[str]]:
    """{'android': [...], 'ios': [...]} read from the build files of one repository; placeholders left out"""
    ids: dict[str, list[str]] = {"android": [], "ios": []}
    for path in build_file_paths(paths):
        data = client.get(f"/repos/{full_name}/contents/{path}")
        if not (data and data.get("content")):
            continue
        text = base64.b64decode(data["content"]).decode("utf-8", "replace")
        for side, pattern in ID_PATTERNS[path.rsplit("/", 1)[-1]]:
            for found in pattern.findall(text):
                if "." not in found or PLACEHOLDER_ID.search(found) or found in ids[side]:
                    continue
                ids[side].append(found)
    return {side: values[:MAXIMUM_IDS_PER_PROJECT] for side, values in ids.items()}


def name_file_paths(paths: list[str]) -> list[str]:
    found = [p for p in paths if p.rsplit("/", 1)[-1] in DISPLAY_NAME_PATTERNS and p.count("/") < NAME_FILE_DEPTH
             and not any(skip in p for skip in ("node_modules/", "Pods/", "/build/", "/test/", "Tests/"))]
    return sorted(found, key=lambda p: (p.count("/"), p))[:NAME_FILES_PER_PROJECT]


def display_names(client, full_name: str, paths: list[str]) -> list[str]:
    """Names the app shows under its icon (app_name, CFBundleDisplayName, app.json name), translations included"""
    names: list[str] = []
    for path in name_file_paths(paths):
        data = client.get(f"/repos/{full_name}/contents/{path}")
        if not (data and data.get("content")):
            continue
        text = base64.b64decode(data["content"]).decode("utf-8", "replace")
        for pattern in DISPLAY_NAME_PATTERNS[path.rsplit("/", 1)[-1]]:
            names += [found.strip() for found in pattern.findall(text) if found.strip() and found.strip() not in names]
    return names


def fetch(url: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 pro-linkedin store check"})
    try:
        with urllib.request.urlopen(request, timeout=PROBE_TIMEOUT_SECONDS) as response:
            return response.status, response.read(MAXIMUM_PAGE_BYTES)
    except urllib.error.HTTPError as error:
        return error.code, b""
    except OSError:
        return 0, b""


def normalized(text: str) -> str:
    return re.sub(r"[^a-z0-9가-힣]", "", text.lower())


def without_subtitle(title: str) -> str:
    """Store title > the name before a subtitle (' - x', ': x', '| x')"""
    return re.split(r"\s[-–—|]\s|\s?:\s", title, maxsplit=1)[0]


def is_same_name(store_title: str, app_names: list[str]) -> bool:
    """Same name ignoring spaces, case, punctuation and a subtitle on either side"""
    wanted = normalized(without_subtitle(store_title))
    return bool(wanted) and any(normalized(without_subtitle(name)) == wanted for name in app_names)


def fits(names: list[str], project_words: list[str]) -> bool:
    """A store title or developer shares a word with the repository, the owner or the package id (3+ letters)"""
    stores = [normalized(n) for n in names if n]
    words = [normalized(w) for w in project_words if len(normalized(w)) >= 3]
    return any(w in s or (len(s) >= 3 and s in w) for s in stores for w in words)


def probe_play(app_id: str) -> tuple[str, dict]:
    """('found' | 'missing' | 'not_checked', {title}); pre-registration pages are not public apps"""
    status, body = fetch(PLAY_DETAILS_URL + quote(app_id))
    if status in RETRY_LATER_STATUSES:
        return "not_checked", {}
    if status != 200:
        return "missing", {}
    text = body.decode("utf-8", "replace")
    if any(word in text for word in PRE_REGISTRATION_WORDS):
        return "missing", {}
    title = re.search(r"<title[^>]*>([^<]+)</title>", text)
    if not title:  # 제목을 못 읽으면 맞는지 알 수 없음: 확인 못 함으로 두고 저장하지 않음
        return "not_checked", {}
    return "found", {"title": title.group(1).split(" - ")[0].strip(), "url": PLAY_DETAILS_URL + app_id}


def probe_apple(bundle_id: str) -> tuple[str, dict]:
    status, body = fetch(f"{APPLE_LOOKUP_URL}?bundleId={quote(bundle_id)}")
    if status in RETRY_LATER_STATUSES:
        return "not_checked", {}
    try:
        results = json.loads(body).get("results") or [] if status == 200 else []
    except ValueError:
        return "not_checked", {}
    if not results or not results[0].get("trackViewUrl"):
        return "missing", {}
    row = results[0]
    if row.get("releaseDate", "") > time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()):  # 사전 예약 = 아직 공개 아님
        return "missing", {}
    return "found", {"title": row.get("trackName", ""), "developer": row.get("artistName", ""), "url": row["trackViewUrl"].split("?")[0]}


def cached_probe(kind: str, app_id: str, probe, cache: dict) -> tuple[str, dict]:
    """Same id asked once per day; an unanswered ask is never kept"""
    key, now = f"{kind}:{app_id}", time.time()
    old = cache.get(key)
    if old and now - old["at"] < CACHE_HOURS * 3600:
        return old["state"], old["data"]
    state, data = probe(app_id)
    if state != "not_checked":
        cache[key] = {"at": now, "state": state, "data": data}
    return state, data


def live_store_links(ids: dict[str, list[str]], project: dict | None = None, cache: dict | None = None) -> dict:
    """Store pages that exist in public, each marked sure or to-confirm, plus the ids the store did not answer for
    A hit is sure only when the repository is not a fork, the user has a real share, and the store title or developer fits the repository"""
    project, cache = project or {}, {} if cache is None else cache
    minimum_share = project.get("minimum_share", 0.2)
    words = [project.get("name", ""), project.get("owner", ""), *[i.split(".")[-1] for i in ids["android"] + ids["ios"]],
             *[i.split(".")[-2] for i in ids["android"] + ids["ios"] if i.count(".") >= 2]]
    links, not_checked = [], []
    for kind, probe, id_list in (("play", probe_play, ids["android"]), ("apple", probe_apple, ids["ios"])):
        for app_id in id_list:
            state, found = cached_probe(kind, app_id, probe, cache)
            if state == "not_checked":
                not_checked.append(app_id)
            elif state == "found":
                why = ("repository is a fork" if project.get("is_fork") else
                       "your share of the commits is small" if project.get("own_share", 1) < minimum_share else
                       None if is_same_name(found.get("title", ""), project.get("display_names", [])) or
                       fits([found.get("title"), found.get("developer")], words) else "store title does not fit the repository")
                links.append({"url": found["url"], "is_live": True, "is_store": True, "found_by": "package id", "store_title": found.get("title", ""),
                              "needs_confirm": bool(why), "confirm_reason": why})
    unique = list({link["url"]: link for link in links}.values())  # 같은 앱을 가리키는 아이디가 여럿이면 한 번만
    return {"links": unique, "not_checked": not_checked}

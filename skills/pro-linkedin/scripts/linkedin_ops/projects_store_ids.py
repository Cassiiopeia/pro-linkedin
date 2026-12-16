"""Store apps found by package id: ids in the repository's build files > public Google Play page, App Store lookup by bundle id"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.request
from urllib.parse import quote

PLAY_DETAILS_URL = "https://play.google.com/store/apps/details?id="
APPLE_LOOKUP_URL = os.environ.get("PRO_LINKEDIN_ITUNES_LOOKUP", "https://itunes.apple.com/lookup")
PROBE_TIMEOUT_SECONDS = 8
BUILD_FILES_PER_PROJECT = 5
MAXIMUM_IDS_PER_PROJECT = 3
BUILD_FILE_DEPTH = 4
PLACEHOLDER_ID = re.compile(r"^com\.example\.|^com\.yourcompany\.|\.tests?$|\.runnertests$|\.widget|\.extension", re.IGNORECASE)
ANDROID_ID = re.compile(r"applicationId\s*=?\s*[\"']([\w.]+)[\"']")
# 파일 이름 > [(구분: android 또는 ios, 아이디를 뽑는 패턴)]
ID_PATTERNS = {
    "build.gradle": [("android", ANDROID_ID)],
    "build.gradle.kts": [("android", ANDROID_ID)],
    "app.json": [("android", re.compile(r"\"package\"\s*:\s*\"([\w.]+)\"")), ("ios", re.compile(r"\"bundleIdentifier\"\s*:\s*\"([\w.]+)\""))],
    "project.pbxproj": [("ios", re.compile(r"PRODUCT_BUNDLE_IDENTIFIER\s*=\s*\"?([\w.]+)\"?;"))],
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


def fetch(url: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 pro-linkedin store check"})
    try:
        with urllib.request.urlopen(request, timeout=PROBE_TIMEOUT_SECONDS) as response:
            return response.status, response.read(1_000_000)
    except urllib.error.HTTPError as error:
        return error.code, b""
    except OSError:
        return 0, b""


def live_store_links(ids: dict[str, list[str]]) -> list[dict]:
    """Store pages that exist in public: Play details page answers 200, App Store lookup finds the bundle id"""
    links = []
    for android_id in ids["android"]:
        status, _ = fetch(PLAY_DETAILS_URL + quote(android_id))
        if status == 200:
            links.append({"url": PLAY_DETAILS_URL + android_id, "is_live": True, "is_store": True, "found_by": "package id"})
    for ios_id in ids["ios"]:
        status, body = fetch(f"{APPLE_LOOKUP_URL}?bundleId={quote(ios_id)}")
        try:
            results = json.loads(body).get("results") or [] if status == 200 else []
        except ValueError:
            results = []
        if results and results[0].get("trackViewUrl"):
            links.append({"url": results[0]["trackViewUrl"].split("?")[0], "is_live": True, "is_store": True, "found_by": "package id"})
    return list({link["url"]: link for link in links}.values())  # 같은 앱을 가리키는 아이디가 여럿이면 한 번만

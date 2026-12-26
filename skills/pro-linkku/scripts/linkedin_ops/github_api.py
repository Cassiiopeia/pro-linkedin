"""GitHub reading with the user's own sign-in: find a token, cached GET, never print or store the token in the repo"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request

from linkedin_ops import creds, store

GIT_COMMAND_TIMEOUT_SECONDS = 15  # git 명령 상한
CACHE_SECONDS = 3600
TIMEOUT_SECONDS = 30
ASK_SCOPES = "a fine-grained token with read-only Metadata and Contents on the repositories to show (organizations: read:org)"


def api_base() -> str:
    return os.environ.get("PRO_LINKKU_GITHUB_API", "https://api.github.com").rstrip("/")


def _run(command: list[str], stdin: str | None = None) -> str:
    try:
        done = subprocess.run(command, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=GIT_COMMAND_TIMEOUT_SECONDS, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"})
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout if done.returncode == 0 else ""


def find_token() -> tuple[str, str]:
    """(token, where it came from): environment > stored keychain entry > gh > git credential; empty when none"""
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(name):
            return os.environ[name], f"environment {name}"
    entry = store.settings()["github_credential"]
    if entry:
        return creds.load(entry)["password"], f"keychain entry {entry}"
    if os.environ.get("PRO_LINKKU_NO_SYSTEM_SIGNIN"):  # tests: never touch the machine's own sign-ins
        return "", "no sign-in (public data only)"
    if shutil.which("gh"):
        token = _run(["gh", "auth", "token"]).strip()
        if token:
            return token, "gh sign-in"
    filled = _run(["git", "credential", "fill"], "protocol=https\nhost=github.com\n\n")
    token = next((line.split("=", 1)[1] for line in filled.splitlines() if line.startswith("password=")), "")
    return (token, "git credential") if token else ("", "no sign-in (public data only)")


class Client:
    """GET with a one-hour file cache; answers None for missing or empty resources"""

    def __init__(self, token: str, is_fresh: bool = False):
        self.token, self.is_fresh, self.requests, self.scopes = token, is_fresh, 0, ""
        self.folder = store.work_folder() / "github-cache"
        self.folder.mkdir(parents=True, exist_ok=True)

    def get(self, path: str):
        # 토큰이 다르면 캐시도 분리 (다른 계정의 비공개 정보가 섞이지 않게)
        key = hashlib.sha256((api_base() + path + "|" + hashlib.sha256(self.token.encode()).hexdigest()).encode()).hexdigest()[:32]
        cached = self.folder / f"{key}.json"
        if not self.is_fresh and cached.is_file() and time.time() - cached.stat().st_mtime < CACHE_SECONDS:
            return json.loads(cached.read_text(encoding="utf-8"))
        data = self._fetch(path)
        cached.write_text(json.dumps(data), encoding="utf-8")
        os.chmod(cached, 0o600)
        return data

    def _fetch(self, path: str, is_retry: bool = False):
        request = urllib.request.Request(api_base() + path, headers={
            "Accept": "application/vnd.github+json", "User-Agent": "pro-linkku",
            **({"Authorization": f"Bearer {self.token}"} if self.token else {})})
        self.requests += 1
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                self.scopes = response.headers.get("X-OAuth-Scopes") or self.scopes
                body = response.read()
                data = json.loads(body) if body else None
        except urllib.error.HTTPError as error:
            if error.code in (404, 409, 451) or (error.code == 403 and "contributors" in path):  # empty or unavailable
                data = None
            else:
                raise store.SettingError(f"GitHub answered {error.code} for {path.split('?')[0]}"
                                         + ("; the hourly limit is used up or the token lacks the right" if error.code in (403, 429) else ""))
        except (urllib.error.URLError, OSError):
            if is_retry:
                raise store.SettingError(f"GitHub could not be reached for {path.split('?')[0]}")
            time.sleep(1)  # 한 번만 다시: 연결 끊김은 대부분 일시적
            return self._fetch(path, True)
        return data

    def get_all(self, path: str, pages: int = 10) -> list:
        rows, mark = [], "&" if "?" in path else "?"
        for page in range(1, pages + 1):
            batch = self.get(f"{path}{mark}per_page=100&page={page}") or []
            rows += batch
            if len(batch) < 100:
                break
        return rows

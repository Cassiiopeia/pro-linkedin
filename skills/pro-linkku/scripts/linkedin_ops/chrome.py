"""One Chrome window with its own profile, reached over the debugging port. It is kept open between commands and
closed by a small watcher when no command has used it for a while, so the port does not stay open"""
from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from linkedin_ops import paths, store

IDLE_SECONDS = 600  # 명령이 없으면 닫음
SIGNIN_IDLE_SECONDS = 1800  # 사람이 창에서 로그인·확인하는 중
SIGNIN_PATHS = ("/login", "/authwall", "/checkpoint", "/uas/", "/signup")
USE_BEAT_SECONDS = 20  # 긴 명령이 도는 동안 "쓰는 중" 을 남기는 간격
_is_beating = False


class BrowserError(RuntimeError):
    def __init__(self, code: str, message: str, next_step: str | None = None):
        super().__init__(message)
        self.code, self.next_step = code, next_step


def executable() -> str:
    explicit = os.environ.get("PRO_LINKKU_CHROME")
    if explicit and not os.path.exists(explicit):  # a path the user set is never replaced by another browser
        raise BrowserError("chrome_path_invalid", "PRO_LINKKU_CHROME points to a file that does not exist",
                           "fix the path, or unset PRO_LINKKU_CHROME to use the browser found on this computer")
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome"]
    places = [explicit] if explicit else []
    for root in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if root:
            places += [os.path.join(root, "Google/Chrome/Application/chrome.exe"),
                       os.path.join(root, "Microsoft/Edge/Application/msedge.exe")]
    places += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    places += [shutil.which(name) for name in names]
    for place in places:
        if place and os.path.exists(place):
            return place
    raise BrowserError("chrome_not_found", "no Chrome, Edge or Chromium was found",
                       "install Chrome, or set PRO_LINKKU_CHROME to the browser's path")


ENDPOINT_TIMEOUT_SECONDS = 5  # 창 응답 대기
START_WAIT_SECONDS = 30  # 새 창의 조종 포트가 열리기를 기다리는 상한
START_POLL_SECONDS = 0.3
CLOSE_WAIT_SECONDS = 10  # 닫은 창이 사라지기를 기다리는 상한
CLOSE_POLL_SECONDS = 0.2
ENDPOINT_TRIES = 3  # 응답이 없을 때만 다시 묻는 횟수


def _state_file():
    return paths.work_dir("browser", f"{store.settings()['browser_profile']}.json")


def endpoint() -> str | None:
    """The address of the open window, or None"""
    state = store.read_json(_state_file(), {})
    if not state:
        return None
    address = f"http://127.0.0.1:{state['port']}"
    for _ in range(ENDPOINT_TRIES):  # 느린 PC 에서 응답만 늦은 창을 닫힌 창으로 보지 않음 (거절은 바로 None)
        try:
            with urllib.request.urlopen(address + "/json/version", timeout=ENDPOINT_TIMEOUT_SECONDS):
                return address
        except OSError as error:
            if not isinstance(getattr(error, "reason", error), TimeoutError):  # 연결 거절 등: 창이 없음
                return None
    return None


def _used_file():
    return _state_file().with_suffix(".used")


def _watcher_file():
    return _state_file().with_suffix(".watch")


def _age(path) -> float:
    try:
        return time.time() - path.stat().st_mtime
    except OSError:
        return float("inf")


def _idle_seconds() -> float:
    chosen = os.environ.get("PRO_LINKKU_IDLE_SECONDS", "")
    return float(chosen) if chosen.isdigit() else IDLE_SECONDS


def _detached() -> dict:
    """A child that stays after the command ends, with no console window of its own"""
    if sys.platform == "win32":
        return {"creationflags": 0x08000000 | 0x00000200}  # CREATE_NO_WINDOW, CREATE_NEW_PROCESS_GROUP
    return {"start_new_session": True}


def _mark_used() -> None:
    """This command uses the window: note it now and as long as the command runs, and see that a watcher is there"""
    global _is_beating
    path = _used_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    if not _is_beating:
        _is_beating = True

        def beat() -> None:
            while True:
                time.sleep(min(USE_BEAT_SECONDS, _idle_seconds() / 3))
                if _state_file().exists():
                    path.touch()

        threading.Thread(target=beat, daemon=True).start()
    if _age(_watcher_file()) > USE_BEAT_SECONDS * 2:
        _watcher_file().touch()
        code = "import sys; sys.path.insert(0, sys.argv[1]); from linkedin_ops import chrome; chrome.watch()"
        subprocess.Popen([sys.executable, "-c", code, str(Path(__file__).resolve().parents[1])], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **_detached())


def _is_signing_in(address: str) -> bool:
    try:
        with urllib.request.urlopen(address + "/json/list", timeout=ENDPOINT_TIMEOUT_SECONDS) as response:
            tabs = json.load(response)
    except (OSError, ValueError):
        return False
    return any(urlsplit(str(tab.get("url", ""))).path.startswith(SIGNIN_PATHS) for tab in tabs if tab.get("type") == "page")


def watch() -> None:
    """Runs in its own process: close the window once it has not been used for a while, then end"""
    while True:
        limit = _idle_seconds()
        time.sleep(min(USE_BEAT_SECONDS, max(limit / 3, 1)))
        address = endpoint()
        if not address:
            break
        _watcher_file().touch()
        if _is_signing_in(address):
            limit = max(limit, SIGNIN_IDLE_SECONDS)
        if _age(_used_file()) <= limit:
            continue
        try:
            with store.single_action_lock():
                if _age(_used_file()) > limit:  # 잠금을 기다리는 사이에 새 명령이 왔을 수 있음
                    close()
                    break
        except store.BusyError:
            continue
    _watcher_file().unlink(missing_ok=True)


def is_home_redirected() -> bool:
    """HOME 이 계정의 실제 홈과 다른지 (macOS 는 이 경우 로그인 키체인을 못 찾아 페이지 이동이 멈춤, #31)"""
    if sys.platform != "darwin":
        return False
    import pwd
    return os.path.realpath(os.path.expanduser("~")) != os.path.realpath(pwd.getpwuid(os.getuid()).pw_dir)


def start() -> str:
    running = endpoint()
    if running:
        _mark_used()
        return running
    settings = store.settings()
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    profile = paths.work_dir("browser", settings["browser_profile"])
    profile.mkdir(parents=True, exist_ok=True)
    arguments = [executable(), f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
                 "--no-first-run", "--no-default-browser-check", "--window-size=1280,900",
                 "--disable-backgrounding-occluded-windows"]
    if not settings["headed"]:
        arguments.append("--headless=new")
    if is_home_redirected():  # 임시 홈에서는 실제 키체인 대신 메모리 키체인 (창을 닫으면 저장한 로그인은 유지 안 됨)
        arguments.append("--use-mock-keychain")
    if os.environ.get("PRO_LINKKU_NO_SANDBOX"):
        arguments.append("--no-sandbox")
    detached = ({"creationflags": 0x00000008 | 0x00000200} if sys.platform == "win32"
                else {"start_new_session": True})
    process = subprocess.Popen([*arguments, "about:blank"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, **detached)
    store.write_json(_state_file(), {"port": port, "pid": process.pid})
    deadline = time.time() + START_WAIT_SECONDS
    while time.time() < deadline:
        address = endpoint()
        if address:
            _mark_used()
            return address
        time.sleep(START_POLL_SECONDS)
    raise BrowserError("browser_start_failed", "the browser did not open its control port", "doctor")


def connect(playwright):
    address = endpoint()
    if not address:
        raise BrowserError("browser_not_open", "the LinkedIn browser window is not open", "login")
    _mark_used()
    return playwright.chromium.connect_over_cdp(address)


def current_page(browser):
    context = browser.contexts[0]
    return context.pages[0] if context.pages else context.new_page()


def playwright_session():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise BrowserError("setup_needed", "Playwright is not installed for pro-linkku", "setup") from error
    return sync_playwright()


def _stop_started_process() -> None:
    pid = store.read_json(_state_file(), {}).get("pid")
    if not pid:
        return
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:
            os.kill(pid, signal.SIGTERM)
    except OSError:
        pass


def close() -> bool:
    """Close through the browser so that it writes its cookies"""
    if not endpoint():
        return False
    with playwright_session() as playwright:
        browser = playwright.chromium.connect_over_cdp(endpoint())  # (닫는 것은 "사용" 이 아님)
        session = browser.new_browser_cdp_session()
        try:
            session.send("Browser.close")
        except Exception:  # the connection drops as the browser exits
            pass
    deadline = time.time() + CLOSE_WAIT_SECONDS
    while endpoint() and time.time() < deadline:
        time.sleep(CLOSE_POLL_SECONDS)
    if endpoint():  # Browser.close did not end it: stop the process we started
        _stop_started_process()
    _state_file().unlink(missing_ok=True)
    return True

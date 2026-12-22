"""One Chrome window with its own profile, kept open between commands and reached over the debugging port"""
from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request

from linkedin_ops import paths, store


class BrowserError(RuntimeError):
    def __init__(self, code: str, message: str, next_step: str | None = None):
        super().__init__(message)
        self.code, self.next_step = code, next_step


def executable() -> str:
    explicit = os.environ.get("PRO_LINKEDIN_CHROME")
    if explicit and not os.path.exists(explicit):  # a path the user set is never replaced by another browser
        raise BrowserError("chrome_path_invalid", "PRO_LINKEDIN_CHROME points to a file that does not exist",
                           "fix the path, or unset PRO_LINKEDIN_CHROME to use the browser found on this computer")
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
                       "install Chrome, or set PRO_LINKEDIN_CHROME to the browser's path")


ENDPOINT_TIMEOUT_SECONDS = 5  # 창 응답 대기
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


def is_home_redirected() -> bool:
    """HOME 이 계정의 실제 홈과 다른지 (macOS 는 이 경우 로그인 키체인을 못 찾아 페이지 이동이 멈춤, #31)"""
    if sys.platform != "darwin":
        return False
    import pwd
    return os.path.realpath(os.path.expanduser("~")) != os.path.realpath(pwd.getpwuid(os.getuid()).pw_dir)


def start() -> str:
    running = endpoint()
    if running:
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
    if os.environ.get("PRO_LINKEDIN_NO_SANDBOX"):
        arguments.append("--no-sandbox")
    detached = ({"creationflags": 0x00000008 | 0x00000200} if sys.platform == "win32"
                else {"start_new_session": True})
    process = subprocess.Popen([*arguments, "about:blank"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, **detached)
    store.write_json(_state_file(), {"port": port, "pid": process.pid})
    deadline = time.time() + 30
    while time.time() < deadline:
        address = endpoint()
        if address:
            return address
        time.sleep(0.3)
    raise BrowserError("browser_start_failed", "the browser did not open its control port", "doctor")


def connect(playwright):
    address = endpoint()
    if not address:
        raise BrowserError("browser_not_open", "the LinkedIn browser window is not open", "login")
    return playwright.chromium.connect_over_cdp(address)


def current_page(browser):
    context = browser.contexts[0]
    return context.pages[0] if context.pages else context.new_page()


def playwright_session():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise BrowserError("setup_needed", "Playwright is not installed for pro-linkedin", "setup") from error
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
        browser = connect(playwright)
        session = browser.new_browser_cdp_session()
        try:
            session.send("Browser.close")
        except Exception:  # the connection drops as the browser exits
            pass
    deadline = time.time() + 10
    while endpoint() and time.time() < deadline:
        time.sleep(0.2)
    if endpoint():  # Browser.close did not end it: stop the process we started
        _stop_started_process()
    _state_file().unlink(missing_ok=True)
    return True

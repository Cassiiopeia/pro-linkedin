#!/usr/bin/env python3
"""Repository checks: Python compiles, JSON parses, files stay small, no secrets or home paths, tests pass"""
import importlib.util
import json
import os
import pathlib
import py_compile
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import venv

ROOT = pathlib.Path(__file__).resolve().parents[1]
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
                    r"AIza[\w-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|[\w.+-]+@(gmail|naver|daum|kakao)\.com|"
                    r"C:\\Users\\|/Users/[a-z])")
problems = []
for path in ROOT.rglob("*"):
    if path.is_dir() or ".git" in path.parts or "node_modules" in path.parts or "__pycache__" in path.parts:
        continue
    text = path.read_text(encoding="utf-8", errors="replace")
    name = path.relative_to(ROOT).as_posix()
    if SECRET.search(text) and name != "tools/check.py":
        problems.append(f"possible secret or personal data: {name}")
    if path.suffix == ".py":
        try:
            py_compile.compile(str(path), doraise=True)
        except py_compile.PyCompileError as error:
            problems.append(f"does not compile: {name}: {error.msg}")
        if len(text.splitlines()) > 450:
            problems.append(f"over 450 lines: {name}")
    if path.suffix == ".json" or path.name == "config.json.example":
        try:
            json.loads(text)
        except ValueError as error:
            problems.append(f"bad JSON: {name}: {error}")
# page_*.py files are joined into one namespace by browser.py: a repeated top-level name silently replaces the first
page_names: dict[str, str] = {}
for path in sorted((ROOT / "skills/pro-linkedin/scripts/linkedin_ops").glob("page_*.py")):
    for name in re.findall(r"^(?:def|class) (\w+)|^([A-Z_][A-Z_0-9]*) =", path.read_text(encoding="utf-8"), re.M):
        name = name[0] or name[1]
        if name in page_names:
            problems.append(f"name defined twice in the joined page engine: {name} ({page_names[name]}, {path.name})")
        page_names[name] = path.name
print("\n".join(problems) or "checks passed")


def stop_browsers_under(folder: str) -> None:
    """Chrome starts detached and outlives a killed test run: stop what runs with a profile inside the folder"""
    needle = f"--user-data-dir={folder}"
    for attempt in range(2):  # polite stop first, then a hard one
        if sys.platform == "win32":
            command = ["powershell", "-NoProfile", "-Command",
                       "Get-CimInstance Win32_Process | ForEach-Object { \"$($_.ProcessId) $($_.CommandLine)\" }"]
        else:
            command = ["ps", "-eo", "pid,command"]
        listing = subprocess.run(command, capture_output=True, text=True, errors="replace").stdout
        pids = [int(line.split()[0]) for line in listing.splitlines() if needle in line and line.split()[0].isdigit()]
        if not pids:
            return
        for pid in pids:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
            else:
                try:
                    os.kill(pid, signal.SIGTERM if attempt == 0 else signal.SIGKILL)
                except OSError:
                    pass
        time.sleep(1)


def python_with_playwright(scratch: str) -> str:
    """This Python when it has Playwright; else a throwaway environment inside the scratch folder (plain checkout)"""
    if importlib.util.find_spec("playwright") and importlib.util.find_spec("keyring"):
        return sys.executable
    print("playwright or keyring is missing: preparing a throwaway test environment", flush=True)
    environment = pathlib.Path(scratch) / "test-venv"
    venv.create(environment, with_pip=True)
    python = environment / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    subprocess.run([str(python), "-m", "pip", "install", "-q", "playwright>=1.40", "keyring>=24"], check=True)
    return str(python)


def run_tests() -> int:
    # every test home is made under this folder, so one sweep covers them all (also on timeout, Ctrl-C, SIGTERM)
    scratch = tempfile.mkdtemp(prefix="pro-linkedin-tests-")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    tests = subprocess.Popen([python_with_playwright(scratch), "-m", "unittest", "discover", "-s", str(ROOT / "tests")],
                             env={**os.environ, "TMPDIR": scratch, "TEMP": scratch, "TMP": scratch})
    try:
        return tests.wait()
    finally:
        if tests.poll() is None:  # interrupted: the test run must not go on and start new browsers
            tests.terminate()
            try:
                tests.wait(timeout=20)
            except subprocess.TimeoutExpired:
                tests.kill()
        stop_browsers_under(scratch)
        shutil.rmtree(scratch, ignore_errors=True)


if not problems and list((ROOT / "tests").glob("test_*.py")):
    sys.exit(run_tests())
sys.exit(1 if problems else 0)

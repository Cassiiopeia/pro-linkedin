#!/usr/bin/env python3
"""Repository checks: Python compiles, JSON parses, files stay small, no secrets or home paths, tests pass"""
import json
import pathlib
import py_compile
import re
import subprocess
import sys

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
if not problems and list((ROOT / "tests").glob("test_*.py")):
    sys.exit(subprocess.call([sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests")]))
sys.exit(1 if problems else 0)

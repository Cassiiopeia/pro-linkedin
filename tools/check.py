#!/usr/bin/env python3
"""Repository checks: Python compiles, JSON parses, no secrets or home paths, the few key tests pass (--quick: without tests)"""
import json
import pathlib
import py_compile
import re
import subprocess
import sys
from urllib.parse import unquote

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
    if path.suffix == ".json" or path.name == "config.json.example":
        try:
            json.loads(text)
        except ValueError as error:
            problems.append(f"bad JSON: {name}: {error}")
# page_*.py files are joined into one namespace by browser.py: a repeated top-level name silently replaces the first
page_names: dict[str, str] = {}
for path in sorted((ROOT / "skills/pro-linkku/scripts/linkedin_ops").glob("page_*.py")):
    for name in re.findall(r"^(?:def|class) (\w+)|^([A-Z_][A-Z_0-9]*) =", path.read_text(encoding="utf-8"), re.M):
        name = name[0] or name[1]
        if name in page_names:
            problems.append(f"name defined twice in the joined page engine: {name} ({page_names[name]}, {path.name})")
        page_names[name] = path.name
# 작업표(proof.json): 양식 섹션과 동작이 빠지지 않았고, 적힌 명령이 실제로 있는지
OPS = ROOT / "skills/pro-linkku/scripts/linkedin_ops"
proof, forms, actions = (json.loads((OPS / name).read_text(encoding="utf-8")) for name in ("proof.json", "form_sections.json", "recipes.json"))
commands = set(re.findall(r'add\("([a-z-]+)", ', (OPS.parent / "linkedin_cli.py").read_text(encoding="utf-8")))
listed = [command for row in proof["tasks"].values() for command in row.values() if command] + list(proof["reading"].values())
for command in listed:
    name, _, argument = command.partition(" ")
    if name not in commands or (name == "prepare" and argument not in actions["actions"]):
        problems.append(f"task table names an unknown command: {command}")
FORM_ROWS = {"certificates": "certifications"}
for name in forms["sections"]:
    if FORM_ROWS.get(name, name) not in proof["tasks"]:
        problems.append(f"task table has no row for the form section: {name}")
if set(proof["sections"]) != set(proof["tasks"]):
    problems.append(f"task table and proof rows differ: {sorted(set(proof['sections']) ^ set(proof['tasks']))}")
# 문서의 상대 링크가 실제 파일을 가리키는지 (웹 주소, 문서 안 위치, 코드 블록은 제외)
CODE_SPAN = re.compile(r"```.*?```|`[^`\n]*`", re.S)
LINK = re.compile(r"\]\((?![a-z]+:|#)([^)\s#]+)|(?:src|href)=\"(?![a-z]+:|#)([^\"#]+)\"")
for path in ROOT.rglob("*.md"):
    if ".git" in path.parts or "node_modules" in path.parts:
        continue
    for groups in LINK.findall(CODE_SPAN.sub("", path.read_text(encoding="utf-8", errors="replace"))):
        target = unquote(groups[0] or groups[1])
        if not (path.parent / target).exists():
            problems.append(f"broken link: {path.relative_to(ROOT).as_posix()} > {target}")
print("\n".join(problems) or "checks passed")

if not problems and "--quick" not in sys.argv:
    sys.exit(subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests")]).returncode)
sys.exit(1 if problems else 0)

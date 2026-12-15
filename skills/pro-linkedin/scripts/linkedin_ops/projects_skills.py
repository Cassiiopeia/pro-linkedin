"""Skills evidence from the user's own commits and project manifest files"""
from __future__ import annotations

import base64
import datetime as dt
import re
import subprocess
from pathlib import Path

MANIFESTS_PER_PROJECT = 6
MANIFEST_DEPTH = 3


def _found_in(text: str, words: dict) -> set[str]:
    return {skill for word, skill in words.items() if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w])", text, re.IGNORECASE)}


def _manifest_paths(paths: list[str], rules: dict) -> list[str]:
    found = [p for p in paths if p.rsplit("/", 1)[-1] in rules["manifests"] and p.count("/") < MANIFEST_DEPTH
             and "node_modules/" not in p]
    return sorted(found, key=lambda p: p.count("/"))[:MANIFESTS_PER_PROJECT]


def _path_tools(paths: list[str]) -> set[str]:
    tools = set()
    if any(p.rsplit("/", 1)[-1] in ("Dockerfile", "docker-compose.yml") for p in paths):
        tools.add("Docker")
    if any(p.startswith(".github/workflows/") for p in paths):
        tools.add("GitHub Actions")
    return tools


def tools_in(client, full_name: str, paths: list[str], rules: dict) -> list[str]:
    """Frameworks and tools named in the manifests of one repository"""
    tools = _path_tools(paths)
    for path in _manifest_paths(paths, rules):
        data = client.get(f"/repos/{full_name}/contents/{path}")
        if data and data.get("content"):
            tools |= _found_in(base64.b64decode(data["content"]).decode("utf-8", "replace"), rules["manifests"][path.rsplit("/", 1)[-1]])
    return sorted(tools)


def local_clones(folder: str, rules: dict) -> list[dict]:
    """Git clones under a folder the user named: own commit count, last activity and manifests only"""
    root, found = Path(folder).expanduser(), []
    email = subprocess.run(["git", "config", "--global", "user.email"], capture_output=True, text=True).stdout.strip()
    for clone in sorted(p.parent for p in root.glob("*/.git")):
        log = subprocess.run(["git", "-C", str(clone), "log", "--author", email, "--format=%cs"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace").stdout.split() if email else []
        if not log:
            continue
        files = subprocess.run(["git", "-C", str(clone), "ls-files"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace").stdout.splitlines()
        tools = _path_tools(files)
        for path in _manifest_paths(files, rules):
            tools |= _found_in((clone / path).read_text(encoding="utf-8", errors="replace"), rules["manifests"][path.rsplit("/", 1)[-1]])
        found.append({"name": clone.name, "full_name": f"local/{clone.name}", "own_commits": len(log), "last_activity": log[0],
                      "languages": {}, "tools": sorted(tools)})
    return found


def evidence(projects: list[dict], rules: dict) -> dict:
    """Skill > in how many projects, latest use, own commits; strongest first; one old toy project is no skill"""
    table: dict[str, dict] = {}
    for project in projects:
        if project.get("own_commits", 0) < rules["minimum_own_commits"]:
            continue
        names = {rules["languages"].get(name, name) for name in project.get("languages", {})} | set(project.get("tools", []))
        for name in names - set(rules["skip"]):
            row = table.setdefault(name, {"skill": name, "projects": [], "last_used": "", "own_commits": 0})
            row["projects"].append(project["full_name"])
            row["last_used"] = max(row["last_used"], project["last_activity"])
            row["own_commits"] += project["own_commits"]
    old = (dt.date.today() - dt.timedelta(days=rules["old_after_days"])).isoformat()
    strong, weak = [], []
    for row in table.values():
        (weak if len(row["projects"]) == 1 and row["last_used"] < old else strong).append(row)
    strong.sort(key=lambda r: (len(r["projects"]), r["last_used"], r["own_commits"]), reverse=True)
    return {"suggested": strong[:rules["maximum_suggestions"]], "weak": [r["skill"] for r in weak + strong[rules["maximum_suggestions"]:]]}

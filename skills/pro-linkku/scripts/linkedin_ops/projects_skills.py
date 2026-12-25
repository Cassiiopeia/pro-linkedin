"""Skills evidence from the user's own commits and project manifest files"""
from __future__ import annotations

import base64
import datetime as dt
import re

MANIFESTS_PER_PROJECT = 6
MANIFEST_DEPTH = 3


def found_in(text: str, words: dict) -> set[str]:
    return {skill for word, skill in words.items() if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w])", text, re.IGNORECASE)}


def manifest_paths(paths: list[str], rules: dict) -> list[str]:
    found = [p for p in paths if p.rsplit("/", 1)[-1] in rules["manifests"] and p.count("/") < MANIFEST_DEPTH
             and "node_modules/" not in p]
    return sorted(found, key=lambda p: p.count("/"))[:MANIFESTS_PER_PROJECT]


def path_tools(paths: list[str]) -> set[str]:
    tools = set()
    if any(p.rsplit("/", 1)[-1] in ("Dockerfile", "docker-compose.yml") for p in paths):
        tools.add("Docker")
    if any(p.startswith(".github/workflows/") for p in paths):
        tools.add("GitHub Actions")
    return tools


def tools_in(client, full_name: str, paths: list[str], rules: dict) -> list[str]:
    """Frameworks and tools named in the manifests of one repository"""
    tools = path_tools(paths)
    for path in manifest_paths(paths, rules):
        data = client.get(f"/repos/{full_name}/contents/{path}")
        if data and data.get("content"):
            tools |= found_in(base64.b64decode(data["content"]).decode("utf-8", "replace"), rules["manifests"][path.rsplit("/", 1)[-1]])
    return sorted(tools)


def evidence(projects: list[dict], rules: dict) -> dict:
    """Skill > in how many projects, latest use, own commits; strongest first; one old toy project is no skill"""
    table: dict[str, dict] = {}
    for project in projects:
        if project.get("own_commits", 0) < rules["minimum_own_commits"]:
            continue
        names = {rules["languages"].get(name, name) for name in project.get("languages", {})} | set(project.get("tools", []))
        for name in names - set(rules["skip"]):
            row = table.setdefault(name, {"skill": name, "projects": [], "last_used": "", "own_commits": 0,
                                          "described_projects": 0, "described_commits": 0})
            row["projects"].append(project["full_name"])
            if project.get("readme_summary") or project.get("description"):
                row["described_projects"] += 1
                row["described_commits"] += project["own_commits"]
            row["last_used"] = max(row["last_used"], project["last_activity"])
            row["own_commits"] += project["own_commits"]
    old = (dt.date.today() - dt.timedelta(days=rules["old_after_days"])).isoformat()
    strong, weak = [], []
    for row in table.values():
        (weak if len(row["projects"]) == 1 and row["last_used"] < old else strong).append(row)
    # 설명 있는 저장소에서 쓴 기술 우선: 설명 없는 저장소가 많아도 순위를 뒤집지 않음
    # 같은 저장소에서 나온 것끼리는 언어가 도구보다 앞
    languages = set(rules["extensions"].values())  # Docker 같은 도구는 언어 목록에서 뺌
    strong.sort(key=lambda r: (r["described_projects"], r["described_commits"], r["skill"] in languages, len(r["projects"]),
                               r["last_used"], r["own_commits"]), reverse=True)
    return {"suggested": strong[:rules["maximum_suggestions"]], "weak": [r["skill"] for r in weak + strong[rules["maximum_suggestions"]:]]}

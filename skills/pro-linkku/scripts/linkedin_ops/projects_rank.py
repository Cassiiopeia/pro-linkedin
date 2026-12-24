"""projects rank: shipped > awarded > well built > own share, points with reasons in words"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

from linkedin_ops import projects_scan

# 이유 문장: 영어, 한국어
REASONS = {
    "store_live": ("on a store and reachable", "스토어에 올라가 있고 열림"),
    "to_confirm": ("a store page with this package id was found: ask the user if it is their app", "같은 패키지 아이디의 스토어 앱이 있음: 본인 앱인지 물어볼 것"),
    "not_checked": ("the store could not be asked (not checked, not 'no site')", "스토어에 물어보지 못함(사이트 유무는 확인 못 함)"),
    "package_live": ("published as a package (library)", "패키지(라이브러리)로 공개되어 있음"), "site_live": ("has a live site", "접속되는 사이트가 있음"),
    "release": ("released ({} releases)", "릴리스 {}회"), "award": ("an award is named in the README", "README 에 수상 내용이 있음"),
    "tests": ("has tests", "테스트가 있음"), "ci": ("has CI", "자동 검사(CI)가 있음"), "readme": ("has a real README", "README 가 갖춰져 있음"),
    "picture": ("has real pictures", "실제 화면 그림이 있음"), "own_share": ("{}% of the commits are yours", "커밋의 {}%가 본인"),
    "recent": ("worked on recently ({})", "최근 작업 ({})"), "stars": ("{} stars", "별 {}개"), "own_commits": ("{} commits of yours", "본인 커밋 {}개")}
README_ENOUGH_CHARACTERS = 800
RECENT_DAYS = 365


def score(project: dict, points: dict, language: str) -> tuple[int, list[str]]:
    total, reasons, column = 0, [], 1 if language == "ko" else 0

    def add(name: str, value: float, detail="") -> None:
        nonlocal total
        if value >= 1:
            total += round(value)
            reasons.append(REASONS[name][column].format(detail))

    rules = projects_scan.load_rules()
    # 작은 지분이 스토어 점수로 가려지지 않게: 지분이 full_points_share 미만이면 비율만큼만
    weight = min(1.0, project["own_share"] / rules["store_match"]["full_points_share"])
    live = [link for link in project.get("links", []) if link["is_live"] and not link.get("needs_confirm")]  # 확인 전인 스토어 앱은 점수 없음
    if any(link["is_store"] and any(host in link["url"] for host in rules["app_store_hosts"]) for link in live):
        add("store_live", points["store_live"] * weight)  # 앱 스토어 공개 > 패키지 저장소(npm, PyPI)보다 위
    elif any(link["is_store"] for link in live):
        add("package_live", points["package_live"] * weight)
    elif live:
        add("site_live", points["site_live"] * weight)
    if any(link.get("needs_confirm") for link in project.get("links", [])):
        reasons.append(REASONS["to_confirm"][column])
    if project.get("store_not_checked"):
        reasons.append(REASONS["not_checked"][column])
    if project.get("releases"):
        add("release", points["release"], len(project["releases"]))
    if project.get("awards"):
        add("award", points["award"])
    add("tests", points["tests"] if project.get("has_tests") else 0)
    add("ci", points["ci"] if project.get("has_ci") else 0)
    add("readme", points["readme"] if project.get("readme_characters", 0) >= README_ENOUGH_CHARACTERS else 0)
    add("picture", points["picture"] if project.get("pictures") else 0)
    add("own_share", points["own_share_max"] * project["own_share"], round(project["own_share"] * 100))
    add("own_commits", min(points["own_commits_max"], project["own_commits"] / 20), project["own_commits"])
    age = (dt.date.today() - dt.date.fromisoformat(project["last_activity"])).days
    add("recent", points["recent_max"] * max(0, 1 - age / RECENT_DAYS), project["last_activity"])
    add("stars", min(points["stars_max"], project.get("stars", 0)), project.get("stars", 0))
    return total, reasons


def _for_draft(row: dict) -> dict:
    """What a draft needs, so nobody has to open projects.json"""
    return {"description": (row.get("description") or "")[:200], "own_share": row.get("own_share"),
            "store_links": [link["url"] for link in row.get("links") or [] if link.get("is_store")]}


def rank(scan_path: str, out: str | None, language: str = "en", top: int = 15) -> dict:
    data = json.loads(Path(scan_path).expanduser().read_text(encoding="utf-8"))
    points = projects_scan.load_rules()["points"]
    rows = []
    for project in data["projects"]:
        total, reasons = score(project, points, language)
        rows.append({"score": total, "reasons": reasons, **{key: project.get(key) for key in (
            "name", "full_name", "url", "description", "needs_ok", "last_activity", "own_commits", "own_share", "awards", "links",
            "pictures", "tools", "languages", "releases")}})
    rows.sort(key=lambda r: (r["score"], r["last_activity"]), reverse=True)
    folder = Path(out).expanduser() if out else Path(scan_path).expanduser().parent
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "projects.json"
    path.write_text(json.dumps({"user": data["user"], "ranked": rows, "skills": data["skills"],
                                "note": "needs_ok: private; ask the user before proposing anything of it"},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    os.chmod(path, 0o600)
    return {"ok": True, "path": str(path), "projects": len(rows),
            "top": [{"name": r["name"], "score": r["score"], "needs_ok": r["needs_ok"], "reasons": r["reasons"][:3],
                     **_for_draft(r)} for r in rows[:top]],
            "summary": f"{len(rows)} projects ranked; needs_ok marks private ones", "next": "show the list; the user picks"}

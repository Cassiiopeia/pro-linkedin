"""projects new: what appeared since the last look (release, award, store, finished project), each told once"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from linkedin_ops import store

SEEN_FILE = "projects-seen.json"
# 종류 > brag 글 종류
BRAG_TYPES = {"award": "award", "store": "launch", "release": "launch", "project": "launch"}


def occasions(projects: list[dict]) -> dict[str, dict]:
    """key > 글감 하나 (같은 일은 같은 key)"""
    found = {}
    for project in projects:
        name = project["name"]

        def add(kind: str, detail: str) -> None:
            found[f"{kind}:{project['full_name']}:{detail}"] = {
                "kind": kind, "project": name, "what": detail, "date": project["last_activity"], "needs_ok": project["needs_ok"],
                "brag_type": BRAG_TYPES[kind], "facts": {"what": f"{name} {detail}".strip(), "link": project.get("url", "")}}

        for line in project.get("awards") or []:
            add("award", line)
        for link in project.get("links") or []:
            if link["is_live"] and link["is_store"]:
                add("store", link["url"])
        if project.get("releases"):
            add("release", project["releases"][0])
        found[f"project:{project['full_name']}"] = {
            "kind": "project", "project": name, "what": project.get("description", ""), "date": project["last_activity"],
            "needs_ok": project["needs_ok"], "brag_type": "launch", "facts": {"what": name, "link": project.get("url", "")},
            "created": project.get("created", "")}
    return found


def news(scan_path: str) -> dict:
    """처음 = 기준만 저장 > 다음부터 = 새로 생긴 것만, 한 번씩"""
    projects = json.loads(Path(scan_path).expanduser().read_text(encoding="utf-8"))["projects"]
    path = store.work_folder() / SEEN_FILE
    seen = store.read_json(path, None)
    now = occasions(projects)
    fresh = []
    if seen is not None:
        since = seen["date"]
        for key, row in now.items():
            # 새 프로젝트는 지난번 이후에 만든 것만 (오래된 저장소가 처음 보이는 경우 제외)
            if key not in seen["keys"] and (row["kind"] != "project" or row["created"] >= since):
                fresh.append(row)
    keys = sorted(set(now) | set(seen["keys"] if seen else []))
    store.write_json(path, {"date": dt.date.today().isoformat(), "keys": keys})
    fresh.sort(key=lambda row: (list(BRAG_TYPES).index(row["kind"]), row["date"]))
    if seen is None:
        return {"ok": True, "is_first_look": True, "new": [], "summary": "remembered what exists now; new things are told from the next look"}
    return {"ok": True, "is_first_look": False, "new": fresh, "summary": f"{len(fresh)} new since the last look",
            "next": "offer one in plain words (needs_ok: ask first); on a yes use `brag plan` with its brag_type and facts" if fresh else "nothing new"}

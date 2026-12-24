"""The local dataset of topics, grouped into series on a calendar. Status: idea > draft > ready > posted"""
from __future__ import annotations

import datetime as dt
import hashlib
import shutil
from pathlib import Path

from linkedin_ops import audience, drafts, sources, store

LATER_FIELDS = ("later_since", "later_reason", "later_missing", "later_new_facts", "later_text", "later_image")
STATUSES = ("idea", "draft", "ready", "posted", "skipped", "later")  # later: 지금은 안 쓰고 나중에 꺼냄
SOURCE_WEIGHT = {"told": 5, "github": 2, "notes": 2, "session": 1}
COMPANY_CHECK = ["company and team names", "internal host, service and repository names", "customer information",
                 "numbers that reveal business data", "anything from internal chats"]


def _path(name: str):
    return store.work_folder() / f"{name}.json"


def load(name: str, default):
    return store.read_json(_path(name), default)


def save(name: str, data) -> None:
    store.write_json(_path(name), data)


def options() -> dict:
    """Sources, themes, disclosure rules and word lists, all set by command"""
    return {"sources": [], "days": 90, "github_user": "", "include_private": False, "note_folders": [],
            "blocked_words": [], "company_folders": [], "disclosure": [], "themes": {}, "per_week": 2,
            **load("writing_options", {})}


def classify(item: dict, chosen: dict) -> dict:
    detail = item["detail"]
    text = f"{item['title']} {detail.get('project', '')}".lower()
    categories = audience.playbook()["categories"]
    scores = {name: sum(word in text for word in data["keywords"]) for name, data in categories.items()}
    category = max(scores, key=scores.get) if any(scores.values()) else (
        "promotion" if item["source"] == "github" else "retrospective" if item["source"] == "session" else "opinion")
    theme = next((name for name, words in chosen["themes"].items() if any(w.lower() in text for w in words)), "")
    is_company = any(folder.lower() == str(detail.get("project", "")).lower() for folder in chosen["company_folders"])
    return {**item, "category": "work" if is_company else category, "theme": theme, "is_company": is_company}


def score(item: dict) -> float:
    detail = item["detail"]
    age = (dt.date.today() - dt.date.fromisoformat(item["date"])).days if item["date"] else 365
    value = SOURCE_WEIGHT.get(item["source"], 1) + max(0, 3 - age / 30) + (2 if item["theme"] else 0)
    if item["source"] == "github":
        value += min(4, detail.get("stars", 0) / 3) + (2 if detail.get("release") else 0) + (1 if detail.get("site") else 0)
        value -= 4 if detail.get("is_archived") or item["title"].endswith(": ") else 0
    return round(value, 2)


def new_fact_names(old_detail: dict, new_detail: dict) -> list[str]:
    """이미 아는 값과 다른 사실만: 새로 생겼거나 값이 바뀐 detail 키 (release, site, solved ...)"""
    return [key for key, value in new_detail.items() if value and old_detail.get(key) != value]


def add(items: list[dict]) -> int:
    """New topics join the backlog; known ones keep their status, series and episode"""
    chosen, backlog = options(), load("backlog", {})
    fresh = 0
    for item in items:
        key = hashlib.sha1(f"{item['source']}|{item['title']}".encode("utf-8")).hexdigest()[:8]
        classified = classify(item, chosen)
        old = backlog.get(key, {"status": "idea", "series": "", "episode": 0})
        fresh += key not in backlog
        carried = {k: old[k] for k in ("status", "series", "episode", *LATER_FIELDS) if k in old}
        backlog[key] = {**classified, **carried, "id": key, "score": score(classified)}
        if old["status"] == "later":
            new_facts = new_fact_names(old.get("detail", {}), item["detail"])
            if new_facts:
                backlog[key]["later_new_facts"] = sorted({*backlog[key].get("later_new_facts", []), *new_facts})
    save("backlog", backlog)
    return fresh


def listed(category: str = "", theme: str = "", series: str = "", status: str = "", limit: int = 20) -> list[dict]:
    rows = [row for row in load("backlog", {}).values()
            if (not category or row["category"] == category) and (not theme or row["theme"] == theme)
            and (not series or row["series"] == series) and (not status or row["status"] == status)]
    rows.sort(key=(lambda r: r["episode"]) if series else (lambda r: -r["score"]))
    return rows[:limit]


def change(topic_id: str, **values) -> dict:
    backlog = load("backlog", {})
    if topic_id not in backlog:
        raise store.SettingError(f"no topic {topic_id!r}")
    if values.get("status") and values["status"] not in STATUSES:
        raise store.SettingError("status must be one of " + ", ".join(STATUSES))
    backlog[topic_id].update({k: v for k, v in values.items() if v not in (None, "")})
    if values.get("status") == "posted":
        backlog[topic_id]["posted_at"] = dt.date.today().isoformat()  # 글 올린 날: 제안 침묵 기간 계산용
    if values.get("status") == "later":
        # 미뤄 둠: 날짜와 새 사실 표시를 새로 시작 (사유·부족한 것은 주어진 값으로)
        backlog[topic_id].update(later_since=dt.date.today().isoformat(), later_new_facts=[])
    elif values.get("status"):
        for field in LATER_FIELDS:
            backlog[topic_id].pop(field, None)
    save("backlog", backlog)
    return backlog[topic_id]


def kept_draft(topic_id: str, draft_id: str) -> dict:
    """미뤄 둔 글의 본문과 그림 사본: 임시 폴더나 초안 정리와 무관하게 남음"""
    draft = drafts.load(draft_id)
    kept = {"later_text": draft["values"].get("text", "")}
    if draft.get("image"):
        folder = store.work_folder() / "later"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / (topic_id + Path(draft["image"]).suffix)
        shutil.copyfile(draft["image"], target)
        kept["later_image"] = str(target)
    return kept


def make_series(name: str, ids: list[str]) -> list[dict]:
    start = max((row["episode"] for row in load("backlog", {}).values() if row["series"] == name), default=0)
    return [change(topic_id, series=name, episode=start + number) for number, topic_id in enumerate(ids, 1)]


def calendar(weeks: int, per_week: int) -> list[dict]:
    """Next open episodes, taking one series after another so no theme takes a whole week"""
    queues: dict = {}
    for row in listed(limit=10_000):
        if row["series"] and row["status"] not in ("posted", "skipped"):
            queues.setdefault(row["series"], []).append(row)
    for rows in queues.values():
        rows.sort(key=lambda r: r["episode"])
    weekdays = [1, 3, 0, 2, 4][:max(1, min(per_week, 5))]
    today = dt.date.today()
    monday = today - dt.timedelta(days=today.weekday())
    slots = sorted(monday + dt.timedelta(weeks=w, days=d) for w in range(weeks + 1) for d in weekdays)
    order = [queues[name][i] for i in range(max(map(len, queues.values()), default=0))
             for name in sorted(queues) if i < len(queues[name])]
    return [{"date": day.isoformat(), "id": row["id"], "series": row["series"], "episode": row["episode"],
             "title": row["title"], "status": row["status"]}
            for day, row in zip([d for d in slots if d >= today], order)]


def refresh(names: list[str], days: int) -> dict:
    chosen = options()
    unknown = [n for n in names if n not in sources.SOURCES]
    if unknown:
        raise store.SettingError(f"unknown source {unknown[0]!r}; known: {', '.join(sources.SOURCES)}")
    found, info = sources.collect(names, days, chosen)
    return {"found": len(found), "new": add(found), **info}

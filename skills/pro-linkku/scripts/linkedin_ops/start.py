"""start: one short answer from what work/ already keeps, so a new talk does not read everything again (no page load)"""
from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

from linkedin_ops import drafts, store

TOP_PROJECTS = 3
LINE_LIMIT = 120
SECONDS_PER_HOUR = 3600


def latest_profile() -> Path | None:
    """가장 최근에 읽은 프로필 사본 (work/profile/<시각>/profile.json)"""
    found = sorted((store.work_folder() / "profile").glob("*/profile.json"))
    return found[-1] if found else None


def update_copy(name: str, value: str) -> None:
    """저장에 성공한 칸만 사본에 반영 (대화용 사본, 덮어쓰기 전 확인은 항상 LinkedIn)"""
    path = latest_profile()
    if not path:
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("snapshot", {})[name] = value
    data[name if name == "about" else "headline_guess"] = value
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _copy_row(section: str, values: dict):
    """저장한 항목 > 프로필 사본의 (칸 이름, 한 줄, 이름) 모양"""
    name = values.get("title") or values.get("name") or values.get("school")
    if section == "experience":
        return "experience", {"lines": [str(v) for v in (name, values.get("company")) if v]}, name
    if section in ("projects", "awards"):
        return section, {"name" if section == "projects" else "title": name}, name
    return section, name, name


def _row_name(row) -> str:
    if isinstance(row, dict):
        return row.get("name") or row.get("title") or next(iter(row.get("lines") or []), "")
    return row


def update_entries(entries: list[dict], is_removed: bool = False) -> None:
    """profile set, form remove 로 바뀐 칸만 사본에 반영 (다음 대화가 같은 것을 다시 권하지 않게)"""
    path = latest_profile()
    if not path:
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    snapshot = data.setdefault("snapshot", {})
    for entry in entries:
        section, values = entry["section"], entry.get("values", {})
        if section == "banner":
            snapshot["has_custom_banner"] = True
            continue
        if section in ("headline", "about"):
            snapshot[section] = values.get(section, "")
            continue
        if section == "certificates":  # 사본에는 개수만 있음
            step = -1 if is_removed else 0 if entry.get("change") else 1
            snapshot["certification_count"] = max(0, snapshot.get("certification_count", 0) + step)
            continue
        key, row, name = _copy_row(section, values)
        rows = snapshot.get(key, [])
        old_name = entry.get("change") or name
        kept = [r for r in rows if _row_name(r) != old_name and _row_name(r) != name]
        if entry.get("change") and not name:  # 이름은 그대로 두고 설명만 고친 수정
            continue
        if not is_removed:
            kept.append(row)
        snapshot[key] = kept
        for counted, count_name in (("featured", "featured_count"), ("education", "education_count")):
            if key == counted:
                snapshot[count_name] = len(kept)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _profile() -> dict | None:
    path = latest_profile()
    if not path:
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    read_at = path.stat().st_mtime if not data.get("read_at") else dt.datetime.fromisoformat(data["read_at"]).timestamp()
    lines = {}
    for name, value in (data.get("snapshot") or {}).items():
        if isinstance(value, str) and value:
            lines[name] = " ".join(value.split())[:LINE_LIMIT]
        elif isinstance(value, (list, int)) and not isinstance(value, bool):
            lines[name] = len(value) if isinstance(value, list) else value
    try:
        day = dt.date.fromtimestamp(int(path.parent.name[:8] and time.mktime(time.strptime(path.parent.name[:8], "%Y%m%d"))))
    except ValueError:
        day = dt.date.fromtimestamp(read_at)
    return {"path": str(path), "is_from_today": day == dt.date.today(), "read_on": day.isoformat(), "sections": lines}


def _projects() -> dict | None:
    path = store.work_folder() / "projects" / "projects.json"
    data = store.read_json(path, None)
    if not data:
        return None
    return {"path": str(path), "github_user": data.get("user"), "age_hours": round((time.time() - path.stat().st_mtime) / SECONDS_PER_HOUR),
            "top": [row["name"] for row in data.get("ranked", []) if not row.get("needs_ok")][:TOP_PROJECTS]}


def _open_drafts() -> list[dict]:
    rows = []
    for path in sorted((store.work_folder() / "drafts").glob("*.json")):
        draft = store.read_json(path, {})
        if draft.get("status") in ("prepared", "filled"):
            rows.append({"id": draft["id"], "action": draft["action"]})
    return rows


def _put_off() -> list[dict]:
    """거절·미룬 답: 판단용 메모이지 금지 목록이 아님"""
    notes = []
    for name in ("next-answers.json", "recommend-decisions.json"):
        for item_id, row in store.read_json(store.work_folder() / name, {}).items():
            if row.get("answer") in ("no", "later", "skip", "none", "never"):
                notes.append({"id": item_id, **{k: row[k] for k in ("answer", "words", "date") if row.get(k)}})
    return notes


def start(language: str) -> dict:
    account = bool(store.settings().get("expected_account"))
    profile, projects = _profile(), _projects()
    if not account:
        step, read = "ask once, then `login` and `profile read`", "references/first-talk.md"
    elif not profile:
        step, read = "ask once, then `profile read`", "references/first-talk.md"
    else:
        facts = f" --facts {projects['path']}" if projects else ""
        step = f"`recommend --input {profile['path']}{facts} --lang {language}`: talk from this copy"
        if not profile["is_from_today"]:
            step = f"the copy is from {profile['read_on']}: `profile read` again, then recommend"
        read = "references/first-talk.md"
    return {"ok": True, "is_account_saved": account, "profile": profile, "projects": projects, "open_drafts": _open_drafts(),
            "put_off": _put_off(), "next": step, "read": read,
            "summary": "from saved files only, no page load; read again if the user says they changed something"}


def command(args) -> dict:
    return start(args.lang)

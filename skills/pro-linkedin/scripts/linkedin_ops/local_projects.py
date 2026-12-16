"""local connect: the user's work in folders they name; git metadata, manifests and README only, nothing leaves the computer"""
from __future__ import annotations

import fnmatch
import re
import subprocess
from pathlib import Path

from linkedin_ops import projects_skills, store

SAVED_FILE = "local-projects.json"
OWNERS_FILE = "github-owners.json"  # 사용자 본인의 GitHub 이름 (connect·scan 이 저장)
README_NAMES = ("readme.md", "readme.rst", "readme.txt", "readme")
SEARCH_DEPTH = 2
REMOTE_PATTERN = re.compile(r"(?:https?://|ssh://)?(?:[^@/]+@)?([^/:]+)[/:]([^/]+)/([^/]+?)(?:\.git)?/?$")


def remember_owner(login: str) -> None:
    path = store.work_folder() / OWNERS_FILE
    store.write_json(path, sorted(set(store.read_json(path, [])) | {login.lower()}))


def saved() -> list[dict]:
    return [p for rows in store.read_json(store.work_folder() / SAVED_FILE, {}).values() for p in rows]


def _git(clone: Path, *args: str) -> list[str]:
    done = subprocess.run(["git", "-C", str(clone), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout.splitlines() if done.returncode == 0 else []


def _clones(root: Path) -> list[Path]:
    """Git 폴더: 지정 폴더 자신 또는 아래 두 단계까지"""
    if (root / ".git").exists():
        return [root]
    found = [p.parent for depth in range(1, SEARCH_DEPTH + 1) for p in root.glob("/".join(["*"] * depth) + "/.git")]
    return sorted(set(found))


def _remote(clone: Path) -> tuple[str, str]:
    """(full_name, owner); 원격이 없으면 ('local/폴더', '')"""
    url = next(iter(_git(clone, "config", "--get", "remote.origin.url")), "")
    match = REMOTE_PATTERN.match(url) if url else None
    if not match:
        return f"local/{clone.name}", ""
    host, owner, name = match.groups()
    return (f"{owner}/{name}" if host == "github.com" else f"{host}/{owner}/{name}"), owner.lower()


def _facts(clone: Path, full_name: str, rules: dict) -> tuple[dict | None, list[str]]:
    """(근거, 읽은 파일): 본인 커밋이 없으면 근거 없음"""
    email = next(iter(_git(clone, "config", "--get", "user.email")), "")
    dates = _git(clone, "log", "--author", f"<{email}>", "--fixed-strings", "--format=%cs") if email else []
    if not dates:
        return None, []
    files = _git(clone, "ls-files")
    skills = rules["skills"]
    read = projects_skills.manifest_paths(files, skills)
    tools = projects_skills.path_tools(files)
    for path in read:
        text = (clone / path).read_text(encoding="utf-8", errors="replace")
        tools |= projects_skills.found_in(text, skills["manifests"][path.rsplit("/", 1)[-1]])
    readme = next((f for f in files if f.lower() in README_NAMES), None)
    lines = (clone / readme).read_text(encoding="utf-8", errors="replace").splitlines() if readme else []
    languages = {skills["extensions"][suffix]: 1 for suffix in {Path(f).suffix for f in files} if suffix in skills["extensions"]}
    fact = {"name": clone.name, "full_name": full_name, "own_commits": len(dates), "last_activity": dates[0], "languages": languages,
            "tools": sorted(tools), "awards": [l.strip(" #*->|")[:200] for l in lines if re.search(rules["award_line"], l)][:5]}
    return fact, read + ([readme] if readme else [])


def connect(folder: str, include: list[str], owners: list[str] | None = None) -> dict:
    """폴더 확인 > 남의 저장소는 먼저 묻기 > 본인 것만 읽기 > 저장"""
    from linkedin_ops import projects_scan  # 순환 참조 방지

    root = Path(folder).expanduser().resolve()
    if not root.is_dir() or root == Path.home() or root == Path(root.anchor):
        return {"ok": False, "code": "bad_folder", "error": "name one folder that holds your work, not the whole home folder"}
    rules, patterns = projects_scan.load_rules(), projects_scan.excluded_patterns()
    own = set(store.read_json(store.work_folder() / OWNERS_FILE, [])) | {o.lower() for o in owners or []}
    found, ask_first, read_files = [], [], {}
    for clone in _clones(root):
        full_name, owner = _remote(clone)
        if any(fnmatch.fnmatch(n.lower(), p.lower()) for n in (full_name, clone.name) for p in patterns):
            continue
        if owner and owner not in own and clone.name not in include:  # 회사 저장소일 수 있음: 파일을 열지 않음
            ask_first.append({"name": clone.name, "belongs_to": full_name.rsplit("/", 1)[0]})
            continue
        fact, read = _facts(clone, full_name, rules)
        if fact:
            found.append(fact)
            read_files[clone.name] = read
    path = store.work_folder() / SAVED_FILE
    data = store.read_json(path, {})
    data[str(root)] = found
    store.write_json(path, data)
    return {"ok": True, "folder": str(root), "projects": [{k: p[k] for k in ("name", "own_commits", "last_activity", "tools")} for p in found],
            "read": read_files, "ask_first": ask_first,
            "summary": f"{len(found)} of your projects read (git history, manifests, README); {len(ask_first)} need a yes first",
            "next": "say what was read; for ask_first ask whether it is work of an employer, and only on a yes: local connect FOLDER --include NAME"}


def with_local_skills(skills: dict) -> dict:
    """GitHub 근거에 없는 로컬 기술을 뒤에 덧붙임"""
    from linkedin_ops import projects_scan

    local = saved()
    if not local:
        return skills
    found = projects_skills.evidence(local, projects_scan.load_rules()["skills"])
    known = {row["skill"] for row in skills.get("suggested", [])} | set(skills.get("weak", []))
    return {"suggested": skills.get("suggested", []) + [r for r in found["suggested"] if r["skill"] not in known],
            "weak": skills.get("weak", [])}


def local_command(args) -> dict:
    path = store.work_folder() / SAVED_FILE
    data = store.read_json(path, {})
    if args.action == "list":
        return {"ok": True, "folders": {f: [p["name"] for p in rows] for f, rows in data.items()}, "summary": f"{len(data)} folders connected"}
    if not args.folder:
        return {"ok": False, "code": "bad_args", "error": f"local {args.action} needs a folder the user named"}
    if args.action == "forget":
        data.pop(str(Path(args.folder).expanduser().resolve()), None)
        store.write_json(path, data)
        return {"ok": True, "summary": "forgotten", "folders": list(data)}
    return connect(args.folder, args.include)

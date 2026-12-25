"""projects scan: facts about the user's repositories (own and organizations) without agent tokens"""
from __future__ import annotations

import base64
import fnmatch
import json
import os
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

from linkedin_ops import github_api, local_projects, projects_skills, projects_store_ids, store

RULES_FILE = Path(__file__).with_name("projects_rules.json")
WORKERS = 16
LINK_TIMEOUT_SECONDS = 8
MAXIMUM_LINKS = 4
MAXIMUM_PICTURES = 6
MAXIMUM_OUTSIDE_REPOS = 15  # others' repositories with the user's commits, newest first
MARKDOWN_IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)|<img[^>]+src=[\"']([^\"']+)")
LINK_PATTERN = re.compile(r"https?://[^\s)\"'<>\]]+")
OG_IMAGE = re.compile(r"<meta[^>]+property=[\"']og:image[\"'][^>]+content=[\"']([^\"']+)", re.IGNORECASE)


def load_rules() -> dict:
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


def excluded_patterns() -> list[str]:
    return store.read_json(store.work_folder() / "projects-exclude.json", [])


def why_left_out(repo: dict, rules: dict, patterns: list[str], is_named: bool = False) -> str | None:
    """Reason a repository is not looked at; None when it is"""
    if any(fnmatch.fnmatch(repo["full_name"].lower(), pattern.lower()) or fnmatch.fnmatch(repo["name"].lower(), pattern.lower())
           for pattern in patterns):
        return "excluded by you"
    if repo.get("fork"):
        return "fork"
    if not repo.get("size"):
        return "empty"
    if repo["name"].lower() in (repo["full_name"].split("/")[0].lower(), ".github"):
        return "profile or organization page, not a project"
    # 사용자가 직접 짚은 저장소는 과제처럼 보여도 봄
    if is_named:
        return None
    words = " ".join([repo["name"], repo.get("description") or "", *repo.get("topics", [])])
    return "looks like course work or practice" if re.search(rules["coursework"], words) else None


def _repo_name(named: str) -> str:
    """owner/name from what the user gave: the name, the address, with or without .git"""
    return re.sub(r"^(https?://)?(www\.)?github\.com/", "", named.strip()).removesuffix(".git").strip("/")


def _worked_in(client, login: str, known: set[str]) -> list[dict]:
    """Repositories of others with commits of this person, outside their own organizations"""
    try:
        found = client.get(f"/search/commits?q=author:{login}&sort=author-date&per_page=100") or {}
    except store.SettingError:  # the search has its own small limit: the rest of the scan goes on
        return []
    names = dict.fromkeys(row["repository"]["full_name"] for row in found.get("items", []) if not row["repository"].get("fork"))
    return [client.get(f"/repos/{name}") for name in [n for n in names if n.lower() not in known][:MAXIMUM_OUTSIDE_REPOS]]


def list_repos(client, login: str, named: list[str] | None = None) -> tuple[list[dict], list[str], list[str]]:
    """(repositories, organizations, named ones that did not open). Private ones only for the account that is signed in"""
    is_own_sign_in = bool(client.token) and str((client.get("/user") or {}).get("login", "")).lower() == login.lower()
    if is_own_sign_in:
        mine = client.get_all("/user/repos?affiliation=owner,collaborator,organization_member&sort=pushed")
        organizations = [o["login"] for o in client.get_all("/user/orgs")]
    else:
        mine = client.get_all(f"/users/{login}/repos?sort=pushed")
        organizations = [o["login"] for o in client.get_all(f"/users/{login}/orgs")]
    for organization in organizations:
        mine += client.get_all(f"/orgs/{organization}/repos?sort=pushed")
    mine += [repo for repo in _worked_in(client, login, {r["full_name"].lower() for r in mine}) if repo]
    not_found = []
    for name in named or []:
        repo = client.get(f"/repos/{_repo_name(name)}")
        if repo:
            mine.append(repo)
        else:
            not_found.append(name)
    unique = {repo["full_name"]: repo for repo in mine}
    return list(unique.values()), organizations, not_found


def more_question(login: str, organizations: list[str]) -> dict:
    """Names what was looked at, so the person sees what is missing"""
    ko = f"조직 {', '.join(organizations)}" if organizations else "조직 없음"
    en = f"the organizations {', '.join(organizations)}" if organizations else "no organizations"
    return {"ko": f"GitHub에서 {login} 저장소와 소속 조직({ko})을 봤어요. 이 중에 꼭 넣고 싶은 프로젝트가 있나요? "
                  "여기 없는 것도 이름이나 링크만 주시면 같이 볼게요.",
            "en": f"I looked at the repositories of {login} and {en}. Which projects do you want on your profile? "
                  "One that is not here: a name or a link is enough."}


NO_ACCOUNT_QUESTION = {"ko": "GitHub 아이디가 있으면 알려 주세요. 없으면 다른 작업물 링크나 하신 일을 말씀해 주셔도 돼요.",
                       "en": "What is your GitHub name? Without one, a link to your work or a few words about it is fine too."}


def check_link(url: str) -> dict:
    """Is the page there; a site's share picture (og:image) comes along"""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 pro-linkku link check"})
    try:
        with urllib.request.urlopen(request, timeout=LINK_TIMEOUT_SECONDS) as response:
            head = response.read(60_000).decode("utf-8", "replace")
            found = OG_IMAGE.search(head)
            return {"url": url, "is_live": response.status < 400, "picture": urljoin(url, found.group(1)) if found else None}
    except Exception:  # any failure only means: not shown as live
        return {"url": url, "is_live": False, "picture": None}


def read_readme(client, full_name: str) -> str:
    data = client.get(f"/repos/{full_name}/readme")
    return base64.b64decode(data["content"]).decode("utf-8", "replace") if data and data.get("content") else ""


def readme_summary(readme: str) -> str:
    """README 첫 설명 문장 (제목, 배지, 표, 링크, 코드 줄 제외)"""
    is_in_code = False
    for line in readme.splitlines():
        text = line.strip()
        if text.startswith("```"):
            is_in_code = not is_in_code
        elif not is_in_code and len(text) >= 20 and text[0] not in "#!<|[-*`=:":
            return re.sub(r"[*_`]|\[([^\]]*)\]\([^)]*\)", r"\1", text)[:200]
    return ""


def readme_title(readme: str) -> str:
    """README 첫 큰 제목"""
    found = re.search(r"^#\s+(.+)$", readme, re.MULTILINE)
    return re.sub(r"[*_`<>\[\]]|\([^)]*://[^)]*\)", "", found.group(1)).strip()[:80] if found else ""


def facts_of(client, repo: dict, login: str, rules: dict, store_cache: dict | None = None) -> dict:
    full_name = repo["full_name"]
    contributors = client.get(f"/repos/{full_name}/contributors?per_page=100") or []
    own = sum(c["contributions"] for c in contributors if c.get("login", "").lower() == login.lower())
    total = sum(c["contributions"] for c in contributors)
    fact = {"name": repo["name"], "full_name": full_name, "url": repo["html_url"], "description": repo.get("description") or "",
            "owner_type": repo["owner"]["type"], "needs_ok": bool(repo["private"]), "is_archived": bool(repo.get("archived")),
            "created": repo["created_at"][:10], "last_activity": repo["pushed_at"][:10], "stars": repo.get("stargazers_count", 0),
            "own_commits": own, "all_commits": total, "own_share": round(own / total, 2) if total else 0.0}
    if not own:
        return {**fact, "left_out": "no commits of yours"}
    readme = read_readme(client, full_name)
    tree = client.get(f"/repos/{full_name}/git/trees/{repo['default_branch']}?recursive=1") or {}
    paths = [item["path"] for item in tree.get("tree", []) if item["type"] == "blob"]
    releases = client.get(f"/repos/{full_name}/releases?per_page=5") or []
    languages = client.get(f"/repos/{full_name}/languages") or {}
    hosts = rules["store_hosts"]
    links = [url.rstrip(".,)") for url in LINK_PATTERN.findall(readme) if any(host in url for host in hosts)]
    if repo.get("homepage"):
        links.insert(0, repo["homepage"] if repo["homepage"].startswith("http") else "https://" + repo["homepage"])
    checked = [check_link(url) for url in list(dict.fromkeys(links))[:MAXIMUM_LINKS]]
    app_ids = {"android": [], "ios": []} if repo["private"] else projects_store_ids.package_ids(client, full_name, paths)
    names = projects_store_ids.display_names(client, full_name, paths) if app_ids["android"] or app_ids["ios"] else []
    asked = projects_store_ids.live_store_links(
        app_ids, {"name": repo["name"], "display_names": names, "owner": repo["owner"]["login"], "is_fork": bool(repo.get("fork")), "own_share": fact["own_share"],
                  "minimum_share": rules["store_match"]["minimum_own_share"]}, store_cache)
    found_by_id = [link for link in asked["links"] if link["url"] not in {c["url"] for c in checked}]
    raw_base = f"https://raw.githubusercontent.com/{full_name}/{repo['default_branch']}/"
    pictures = [urljoin(raw_base, a or b) for a, b in MARKDOWN_IMAGE.findall(readme)]
    pictures = [p for p in pictures if not any(badge in p for badge in rules["badge_hosts"])]
    pictures += [link["picture"] for link in checked if link["picture"]]
    return {**fact, "languages": languages,
            "readme_characters": len(readme), "readme_summary": readme_summary(readme), "readme_title": readme_title(readme),
            "has_tests": any(re.search(r"(^|/)(tests?|__tests__|spec)/|(_test|\.test|\.spec|Test)\.\w+$", p) for p in paths),
            "has_ci": any(p.startswith(".github/workflows/") or p in (".gitlab-ci.yml", "Jenkinsfile") for p in paths),
            "releases": [r["tag_name"] for r in releases],
            "links": [{"url": c["url"], "is_live": c["is_live"], "is_store": any(h in c["url"] for h in hosts)} for c in checked] + found_by_id,
            "app_ids": app_ids, "app_names": names, "store_not_checked": asked["not_checked"],
            "awards": [line.strip(" #*->|")[:200] for line in readme.splitlines() if re.search(rules["award_line"], line)][:5],
            "pictures": list(dict.fromkeys(pictures))[:MAXIMUM_PICTURES],
            "tools": projects_skills.tools_in(client, full_name, paths, rules["skills"])}


def store_question(projects: list[dict]) -> dict | None:
    """ONE question for every store app that stays open (fork, small share, name does not fit)"""
    apps = [{"project": p["full_name"], "store_title": link.get("store_title", ""), "store_url": link["url"], "why": link["confirm_reason"]}
            for p in projects for link in p["links"] if link.get("needs_confirm")]
    return {"ask": "이 앱들이 본인 앱 맞나요? (Are these your apps?)", "apps": apps} if apps else None


def scan(out: str, user: str | None = None, clones: str | None = None, is_fresh: bool = False, named: list[str] | None = None) -> dict:
    started, rules = time.time(), load_rules()
    token, source = github_api.find_token()
    client = github_api.Client(token, is_fresh)
    login = user or ((client.get("/user") or {}).get("login") if token else None)
    if not login:
        return {"ok": False, "code": "github_user_needed", "summary": "no GitHub sign-in found and no --user given",
                "ask_user": NO_ACCOUNT_QUESTION,
                "next": "`github connect`, or `projects scan --user NAME` for public data only"}
    repos, organizations, not_found = list_repos(client, login, named)
    patterns = excluded_patterns()
    named_repos = {_repo_name(name).lower() for name in named or []}
    reasons = {r["full_name"]: why_left_out(r, rules, patterns, r["full_name"].lower() in named_repos) for r in repos}
    left_out = [{"full_name": name, "reason": reason} for name, reason in reasons.items() if reason]
    wanted = [r for r in repos if not reasons[r["full_name"]]]
    store_cache_file = store.work_folder() / "store-probe-cache.json"
    store_cache = {} if is_fresh else store.read_json(store_cache_file, {})  # --fresh: 스토어도 다시 물어봄
    with ThreadPoolExecutor(WORKERS) as pool:
        facts = list(pool.map(lambda repo: facts_of(client, repo, login, rules, store_cache), wanted))
    store.write_json(store_cache_file, store_cache)
    left_out += [{"full_name": f["full_name"], "reason": f["left_out"]} for f in facts if f.get("left_out")]
    projects = [f for f in facts if not f.get("left_out")]
    if clones:
        local_projects.connect(clones, [], [login])
    scanned = {p["full_name"].lower() for p in projects}
    local = [p for p in local_projects.saved() if p["full_name"].lower() not in scanned]  # GitHub 에서 본 것은 한 번만
    result = {"scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "user": login, "organizations": organizations, "sign_in": source,
              "projects": projects, "left_out": left_out, "local": local, "store_question": store_question(projects),
              "skills": projects_skills.evidence(projects + local, rules["skills"])}
    folder = Path(out).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "scan.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    os.chmod(path, 0o600)
    return {"ok": True, "path": str(path), "projects": len(projects), "left_out": len(left_out), "organizations": organizations,
            "not_found": not_found, "ask_more": more_question(login, organizations),
            "skills": len(result["skills"]["suggested"]), "requests": client.requests, "seconds": round(time.time() - started, 1),
            "user": login, "sign_in": source, "summary": f"{login}: {len(projects)} projects of {len(repos)} repositories, {len(organizations)} organizations, "
                                          f"{round(time.time() - started, 1)} s", "next": f"projects rank --scan {path}"}

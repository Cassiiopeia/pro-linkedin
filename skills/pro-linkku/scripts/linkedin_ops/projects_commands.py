"""CLI handlers: github connect, projects scan | rank | exclude"""
from __future__ import annotations

import getpass
import sys
from pathlib import Path

from linkedin_ops import creds, github_api, local_projects, paths, projects_news, projects_rank, projects_scan, projects_shots, store

KEYCHAIN_ENTRY = "github"
# where the account was found, in words a person knows
SOURCE_WORDS = {"gh sign-in": ("GitHub CLI", "GitHub CLI"), "git credential": ("Git", "Git")}


def _whose_account(login: str, source: str) -> dict:
    """The user never told us this account: say which one it is and where it came from, then ask"""
    ko, en = SOURCE_WORDS.get(source, ("저장해 둔 로그인", "a saved sign-in"))
    return {"ask_user": {"ko": f"이 컴퓨터의 {ko} 설정에서 GitHub 계정을 찾았어요: {login}. 여기에 올리신 작업을 살펴볼까요? "
                               "다른 계정이면 이름을 알려 주세요.",
                         "en": f"I found the GitHub account {login}, signed in on this computer through {en}. "
                               "May I look at the work there? If it is another account, tell me its name."},
            "next": f"ask; then {paths.cli_command()} projects scan --user {login} (or the name they give)"}


def github_command(args) -> dict:
    """connect: which sign-in is used and what it sees; --token asks for one hidden in the user's own terminal"""
    if args.token:
        if not sys.stdin.isatty():
            return {"ok": False, "code": "terminal_needed", "summary": "the token is typed by the user in their own terminal",
                    "next": "ask the user to run `github connect --token` themselves"}
        token = getpass.getpass(f"GitHub token ({github_api.ASK_SCOPES}): ").strip()
        login = (github_api.Client(token, True).get("/user") or {}).get("login")
        if not login:
            return {"ok": False, "code": "token_refused", "summary": "GitHub did not accept that token"}
        creds.save(KEYCHAIN_ENTRY, login, token)
        store.change_setting("github_credential", KEYCHAIN_ENTRY)
    token, source = github_api.find_token()
    if not token:
        return {"ok": True, "is_connected": False, "summary": "no GitHub sign-in found: only public data can be read",
                "ask_user": projects_scan.NO_ACCOUNT_QUESTION,
                "next": "ask, then `projects scan --user NAME`",
                "token_to_ask_for": github_api.ASK_SCOPES}
    client = github_api.Client(token, True)
    login = (client.get("/user") or {}).get("login")
    if not login:
        return {"ok": False, "code": "token_refused", "summary": f"GitHub did not say who the sign-in from {source} belongs to",
                "ask_user": projects_scan.NO_ACCOUNT_QUESTION, "next": "ask, then `projects scan --user NAME`"}
    organizations = [o["login"] for o in client.get_all("/user/orgs")]
    local_projects.remember_owner(login)
    wide = [scope for scope in client.scopes.replace(" ", "").split(",") if scope in ("repo", "admin:org", "delete_repo", "workflow")]
    return {"ok": True, "is_connected": True, "user": login, "organizations": organizations, "source": source,
            "note": f"this sign-in can also write ({', '.join(wide)}); only reading is done" if wide else "read only",
            "summary": f"connected as {login} through {source}; {len(organizations)} organizations", **_whose_account(login, source)}


def projects_command(args) -> dict:
    if args.action == "exclude":
        patterns = projects_scan.excluded_patterns()
        if args.pattern:
            patterns = sorted(set(patterns) | {args.pattern})
            store.write_json(store.work_folder() / "projects-exclude.json", patterns)
        return {"ok": True, "excluded": patterns, "summary": f"{len(patterns)} exclusion rules"}
    if args.action == "new":
        if not args.scan:
            return {"ok": False, "code": "bad_args", "error": "projects new needs --scan FILE"}
        return projects_news.news(args.scan)
    if args.action == "shots":
        if not args.scan or not args.out:
            return {"ok": False, "code": "bad_args", "error": "projects shots needs --scan FILE and --out DIR"}
        return projects_shots.shots(args.scan, args.out, args.only, args.fresh)
    if args.action == "rank":
        if not args.scan:
            return {"ok": False, "code": "bad_args", "error": "projects rank needs --scan FILE"}
        return projects_rank.rank(args.scan, args.out, args.lang, args.top)
    out = args.out or str(store.work_folder() / "projects")
    result = projects_scan.scan(out, args.user, args.clones, args.fresh, args.repo)
    if result.get("ok"):
        result["next"] = f"{paths.cli_command()} projects rank --scan {Path(out).expanduser() / 'scan.json'} --lang ko|en"
    return result

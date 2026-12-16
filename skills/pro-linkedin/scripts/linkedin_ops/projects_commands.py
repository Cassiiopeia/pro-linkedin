"""CLI handlers: github connect, projects scan | rank | exclude"""
from __future__ import annotations

import getpass
import sys

from linkedin_ops import creds, github_api, local_projects, projects_news, projects_rank, projects_scan, projects_shots, store

KEYCHAIN_ENTRY = "github"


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
                "next": "`projects scan --user NAME`, or the user runs `github connect --token` for private and organization repositories",
                "token_to_ask_for": github_api.ASK_SCOPES}
    client = github_api.Client(token, True)
    login = (client.get("/user") or {}).get("login")
    organizations = [o["login"] for o in client.get_all("/user/orgs")]
    if login:
        local_projects.remember_owner(login)
    wide = [scope for scope in client.scopes.replace(" ", "").split(",") if scope in ("repo", "admin:org", "delete_repo", "workflow")]
    return {"ok": True, "is_connected": True, "user": login, "organizations": organizations, "source": source,
            "note": f"this sign-in can also write ({', '.join(wide)}); only reading is done" if wide else "read only",
            "summary": f"connected as {login} through {source}; {len(organizations)} organizations", "next": "projects scan --out DIR"}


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
    if not args.out:
        return {"ok": False, "code": "bad_args", "error": "projects scan needs --out DIR"}
    return projects_scan.scan(args.out, args.user, args.clones, args.fresh)

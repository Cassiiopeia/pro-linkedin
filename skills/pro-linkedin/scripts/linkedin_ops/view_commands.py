"""`view`: which page answers which question > one read of that page"""
from __future__ import annotations

from urllib.parse import quote_plus, urlsplit

from linkedin_ops import browser, recipes, store

# 주소가 고정된 화면
FIXED_PATHS = {
    "feed": "/feed/",
    "badges": "/feed/",
    "invitations": "/mynetwork/invitation-manager/",
    "connections": "/mynetwork/invite-connect/connections/",
    "following": "/mynetwork/network-manager/people-follow/following/",
    "pages": "/mynetwork/network-manager/company/",
    "newsletters": "/mynetwork/network-manager/newsletters/",
    "saved": "/my-items/saved-posts/",
    "groups": "/groups/",
    "events": "/events/",
    "jobs": "/jobs/",
    "messages": "/messaging/",
}
# 검색 종류 > 결과 화면 이름
SEARCH_TYPES = {"all": "all", "people": "people", "companies": "companies", "posts": "content",
                "jobs": "jobs", "groups": "groups", "events": "events"}
JOBS_PER_PAGE = 25
COMPANY_TABS = ("home", "about", "posts", "jobs", "people")
TARGETS = [*FIXED_PATHS, "profile", "company", "post", "search", "page"]
# 열기만 해도 무언가 바뀌거나 쓰기 화면인 주소
ACTING_PATH_MARKS = ("/logout", "/uas/", "/checkpoint", "/edit/", "/psettings", "/mypreferences", "compose")
SIDE_EFFECTS = {
    "profile": "the owner of the profile can see that it was viewed",
    "invitations": "opening it clears the invitation badge",
    "messages": "opening it can mark the newest conversation as read, and the sender may see that",
}
MAX_ROUNDS = 20
MAX_CHARS = 60000


def linkedin_path(url: str) -> str | None:
    """Full address or path > path with query on the site; None for another site"""
    parts = urlsplit(url)
    host = parts.hostname or ""
    if host and host != urlsplit(recipes.base_url()).hostname and not host.endswith("linkedin.com"):
        return None
    if not parts.path.startswith("/"):
        return None
    return parts.path + (f"?{parts.query}" if parts.query else "")


def target_path(args) -> str | dict:
    """The page of this target, or a `bad_args` answer"""
    def refuse(error: str, next_step: str) -> dict:
        return {"ok": False, "code": "bad_args", "error": error, "next": next_step}

    if args.target in FIXED_PATHS:
        return FIXED_PATHS[args.target]
    if args.target == "search":
        if not args.query:
            return refuse("view search needs --query", 'view search --query "..." --type people')
        # 채용은 통합 검색이 0건으로 답함: 채용 전용 검색 화면 (한 쪽 25건)
        if args.type == "jobs":
            start_part = f"&start={(args.page - 1) * JOBS_PER_PAGE}" if args.page > 1 else ""
            return f"/jobs/search/?keywords={quote_plus(args.query)}{start_part}"
        page_part = f"&page={args.page}" if args.page > 1 else ""
        return f"/search/results/{SEARCH_TYPES[args.type]}/?keywords={quote_plus(args.query)}{page_part}"
    if args.target == "profile" and not args.url:
        return "/in/me/"
    if not args.url:
        return refuse(f"view {args.target} needs --url", "take the address from the links of `view search`")
    if args.target == "post":
        return recipes.post_path(args.url)
    path = linkedin_path(args.url)
    if path is None:
        return refuse("--url must be a LinkedIn address or a path starting with /", "view page --url /...")
    if args.target in ("profile", "company"):
        prefix = "/in/" if args.target == "profile" else "/company/"
        if not path.startswith(prefix):
            return refuse(f"view {args.target} takes an address under {prefix}", "view page --url " + path)
        base = prefix + path[len(prefix):].split("?")[0].split("/")[0] + "/"
        if args.target == "profile":
            return base
        return base if args.tab == "home" else f"{base}{args.tab}/"
    if any(mark in path for mark in ACTING_PATH_MARKS):
        return refuse("that address acts or edits; view only reads", "use the matching command of this skill")
    if path.startswith("/messaging"):
        return refuse("messages have their own target", "view messages")
    return path


def command(args) -> dict:
    path = target_path(args)
    if isinstance(path, dict):
        return path
    if not 0 <= args.rounds <= MAX_ROUNDS or not 500 <= args.max_chars <= MAX_CHARS or args.page < 1:
        return {"ok": False, "code": "bad_args", "error": f"--rounds 0-{MAX_ROUNDS}, --max-chars 500-{MAX_CHARS}, --page 1 or more"}
    side_effect = SIDE_EFFECTS.get(args.target) if not (args.target == "profile" and not args.url) else None
    # 읽음 처리는 되돌릴 수 없음: 사용자 동의 전에는 화면을 열지 않음
    if args.target == "messages" and not args.confirm_read:
        return {"ok": False, "code": "needs_confirmation", "side_effect": side_effect, "page_loads": 0,
                "next": "tell the user this in one sentence; only after their yes: view messages --confirm-read "
                        "(`view badges` shows the unread count without opening anything)"}
    plan = {"mode": "view", "kind": args.target, "url": path, "rounds": args.rounds, "max_chars": args.max_chars}
    with store.single_action_lock():
        result = browser.run_engine(plan, timeout=180)
    if side_effect and result.get("ok"):
        result["side_effect"] = side_effect
    return result

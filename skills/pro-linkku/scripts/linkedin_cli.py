#!/usr/bin/env python3
"""linkedin_cli: pro-linkku — manage the user's own LinkedIn profile and posts in a browser they signed in to.
Output is always JSON (ok, code, summary, next). Standard library only; extras installs only its own folder.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def use_own_python() -> None:
    """After `setup`, commands run in the environment that has Playwright and the keychain library"""
    from linkedin_ops.paths import venv_python
    target = venv_python()
    if target.exists() and Path(sys.prefix).resolve() != target.parent.parent.resolve() and "setup" not in sys.argv[1:2]:
        sys.exit(subprocess.call([str(target), str(Path(__file__).resolve()), *sys.argv[1:]]))


if __name__ == "__main__":  # 아래 import 전에 넘김: 뒤에서 넘기면 모듈을 두 번 읽음
    use_own_python()
    from linkedin_ops.system import use_system_certificates
    use_system_certificates()

from linkedin_ops import input_text, system  # noqa: E402
from linkedin_ops import audience, browser, commands, drafts, history, limits, paths, recipes, store  # noqa: E402
from linkedin_ops.input_text import unmarked  # noqa: E402
from linkedin_ops import banner, photo_sheet, set_preview, start, brag, certificate_photo, creds, form_session, install, local_projects, memory, next_gap, phone, profile_commands, projects_commands, realtest, recommend, links_check, signin_choice, story, view_commands, writing_commands  # noqa: E402
from linkedin_ops.json_arguments import (BadArgumentsExit, JsonArgumentParser, bad_args_response,  # noqa: E402
                                         render_fields, split_output_options)

BRIEF_KEYS = ("ok", "code", "summary", "next", "error", "draft", "preview", "confirm_code", "ask_user", "attach", "attach_note", "home_note")


def build_parser() -> JsonArgumentParser:
    parser = JsonArgumentParser(prog=os.environ.get("PRO_LINKKU_COMMAND", "linkedin_cli.py"), description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, handler, help_text: str):
        command = sub.add_parser(name, help=help_text)
        command.set_defaults(handler=handler)
        return command

    config = add("config", commands.config_command, "show or change settings (the agent does this, not the user)")
    config.add_argument("action", nargs="?", choices=["show", "set", "unset"], default="show")
    config.add_argument("--key", help="a setting, or a limit: " + ", ".join(limits.TABLE))
    config.add_argument("--until", help="set: a limit holds this long, then comes back: today, YYYY-MM-DD or \"YYYY-MM-DD HH:MM\"")
    config.add_argument("--value")
    config.add_argument("--said", help="the user's own words, for a change that loosens account protection")
    add("doctor", commands.doctor_command, "check the browser, packages and settings").add_argument(
        "--site", action="store_true", help="also look for each page's first control on the live site")
    login = add("login", commands.login_command, "open the browser window and sign in")
    login.add_argument("--wait", type=int, help="seconds to wait until the user is signed in (window: answers at once by default; stored sign-in: 180)")
    login.add_argument("--method", choices=signin_choice.METHODS, help="manual: in the window, any way LinkedIn offers (default); google or password: a stored sign-in")
    login.add_argument("--account", help="name of the stored sign-in (google and password)")
    login.add_argument("--said", help="the person's own yes to a stored sign-in (google and password)")
    login.add_argument("--ask", action="store_true", help="ask the user whether later sign-ins should run by themselves")
    add("status", commands.status_command, "is the window signed in")
    realtest_command = add("realtest", realtest.command, "real-account test mode: baseline, one connections-only test post, comparison")
    realtest_command.add_argument("action", choices=["start", "status", "find", "finish"])
    realtest_command.add_argument("--allow-text", action="append", help="start: a text file the owner chose for a real post (repeatable)")
    realtest_command.add_argument("--allow-image", action="append", help="start: an image file the owner chose for a real post (repeatable)")
    window = add("browser", phone.shot, "masked picture of the present window, to attach to the chat")
    window.add_argument("action", choices=["shot"])
    window.add_argument("--out")
    photo = add("award-photo", certificate_photo.command, "prepare a certificate photo and the award fields (no website is touched)")
    photo.add_argument("--image", required=True)
    photo.add_argument("--title", required=True, help="read from the certificate")
    photo.add_argument("--issuer")
    photo.add_argument("--month", type=int)
    photo.add_argument("--year", type=int)
    photo.add_argument("--description")
    photo.add_argument("--rotate", type=int, default=0, help="extra turn clockwise: 0, 90, 180, 270")
    photo.add_argument("--crop", help="x,y,w,h as fractions 0..1")
    photo.add_argument("--mask", action="append", help="x,y,w,h fraction box to black out (birth date, number); repeatable")
    add("close", commands.close_command, "close the browser window")
    add("actions", commands.actions_command, "what can be done, and when it last worked here")
    add("show", commands.show_command, "steps and labels of one action").add_argument("action")
    prepare = add("prepare", commands.prepare_for_approval, "store a draft and print what the user must approve")
    prepare.add_argument("action")
    prepare.add_argument("--input", required=True, help="JSON file of fields, or - for standard input")
    fill = add("fill", commands.fill_command, "fill the form; saves and sends nothing")
    fill.add_argument("draft")
    fill.add_argument("--pick", help='post: another choice from the photo sheet, e.g. "3,1,5" (the whole set is filled again)')
    fill.add_argument("--images", nargs="+", help="post: another picture list, in order")
    submit = add("submit", commands.submit_command, "press the final button once")
    submit.add_argument("draft")
    submit.add_argument("--confirm", required=True, help="confirm_code of the content the user approved")
    limit = add("limit", history.limit_command, "changes of the last 24 hours; allow: a few more, only after the user's yes")
    limit.add_argument("action", choices=["show", "allow"])
    limit.add_argument("--pages", type=int, help="allow: page loads the user allowed on top, for yes_valid_minutes")
    limit.add_argument("--said", help="allow: the user's own words")
    limit.add_argument("--count", type=int, default=1, help="allow: how many changes the user named (up to changes_per_yes)")
    read = add("read", lambda args: view_commands.mark_untrusted(commands.read_command(args)), "read your own pages; nothing is pressed")
    read.add_argument("what", choices=["honors", "certifications", "education", "photo-current", "comments", "posts", "post-stats",
                                       "viewers",
                                       "notifications"])
    read.add_argument("--url", help="post address or number (comments, post-stats)")
    read.add_argument("--limit", type=int, default=20, help="rows of posts or notifications (1-100)")
    view = add("view", lambda args: view_commands.mark_untrusted(view_commands.command(args)), "read any LinkedIn page: feed, profiles, company pages, search, posts, messages; nothing is written")
    view.add_argument("target", choices=view_commands.TARGETS)
    view.add_argument("--url", help="profile, company, post, page: address or path")
    view.add_argument("--query", help="search: words to look for")
    view.add_argument("--type", choices=list(view_commands.SEARCH_TYPES), default="all", help="search: what to look for")
    view.add_argument("--page", type=int, default=1, help="search: result page")
    view.add_argument("--tab", choices=view_commands.COMPANY_TABS, default="home", help="company: which tab")
    view.add_argument("--rounds", type=int, default=3, help="screens to scroll down (0-20)")
    view.add_argument("--as-text", action="store_true", help="feed: the whole page as text instead of the list of posts")
    view.add_argument("--max-chars", type=int, default=12000, help="longest text returned")
    view.add_argument("--confirm-seen", "--confirm-read", action="store_true",
                      help="messages or another person's profile: the user agreed to this one visit being noticed")
    add("drafts", commands.drafts_command, "list drafts")
    add("discard", commands.discard_command, "remove a draft").add_argument("draft")
    add("history", commands.history_command, "recent runs, what worked and notes").add_argument(
        "--times", action="store_true", help="only how long each command took and how much it printed")
    add("note", commands.note_command, "remember something about the site on this computer").add_argument("text")
    override = add("override", commands.override_command, "keep a working label or address on this computer")
    override.add_argument("action")
    override.add_argument("--step")
    override.add_argument("--names", help="labels separated by |")
    override.add_argument("--url")
    override.add_argument("--reset", action="store_true")
    feed = add("audience", audience.command, "how the user's network writes and what gets reactions (counts only)")
    feed.add_argument("action", choices=["run", "report"])
    feed.add_argument("--limit", type=int, default=100)
    for name, handler, actions, flags, help_text in (
            ("writing", writing_commands.setup, ["show", "set", "unset"], ["key", "value"],
             "choose sources, themes and disclosure rules"),
            ("topics", writing_commands.topics, ["list", "refresh", "add", "set", "nudge"],
             ["sources", "title", "date", "category", "theme", "series", "status", "id", "reason", "missing", "repo", "session", "draft", "text"], "the backlog of things to post"),
            ("series", writing_commands.series, ["add", "calendar"], ["name", "ids"], "group topics and plan dates"),
            ("voice", writing_commands.voice, ["show", "set", "unset", "learn", "forget"], ["key", "value", "skip", "input"], "the user's tone and rules; learn: habits from their own posts"),
            ("memory", memory.command, ["recall", "learn", "forget", "tidy"],
             ["text", "kind", "tags", "before", "after", "id", "query", "input"],
             "lessons from the user's own edits and feedback, on this computer")):
        command = add(name, handler, help_text)
        command.add_argument("action", choices=actions)
        for flag in flags:
            command.add_argument("--" + flag)
        if name in ("topics", "memory"):
            command.add_argument("--limit", type=int, default=20)
        if name == "voice":
            command.add_argument("--limit", type=int, default=5, help="learn: how many recent posts")
        if name == "topics":
            command.add_argument("--days", type=int)
            command.add_argument("--is-private", action="store_true", help="nudge: the repository is private")
        if name == "series":
            command.add_argument("--weeks", type=int, default=4)
            command.add_argument("--per-week", type=int)
    stories = add("story", story.command, "keep the material of a post (thoughts, scenes, facts with their source), say what is missing, check the draft against it")
    stories.add_argument("action", choices=["add", "show", "check", "keep"])
    stories.add_argument("--input", default="-", help="JSON; add: title, kind, items [{part, text, source}], no_answer; check: title, text; keep: title, text, is_accepted")
    stories.add_argument("--title", default="", help="show: which one")
    stories.add_argument("--version", type=int, default=0, help="show: the text of that shown version")
    bragging = add("brag", brag.brag_command, "plan, check, card and preview of a 'proud of it' news (post, card, matching profile section)")
    bragging.add_argument("action", choices=["plan", "check", "card", "preview"])
    bragging.add_argument("--input", default="-", help="JSON: type, language, facts, text, card; - for stdin")
    bragging.add_argument("--out", help="card: PNG path; preview: file base (writes .html and .png)")
    banners = add("banner", banner.banner_command, "make a 1584x396 profile banner (check, render, directions) or Featured tiles from real screens (tiles)")
    banners.add_argument("action", choices=["check", "render", "directions", "tiles"])
    banners.add_argument("--input", default="-", help="spec JSON (template, text, ground, proof_image); - for stdin")
    banners.add_argument("--out", help="PNG path for render; a folder for directions and tiles")
    featured = add("featured", set_preview.command, "one picture of the Featured row (and banner, headline, About) before anything goes public")
    featured.add_argument("action", choices=["preview"])
    featured.add_argument("--input", default="-", help="JSON {cards:[{title,description,link,picture?}], banner:{image}?, headline?, about?}; - for stdin")
    featured.add_argument("--change", type=int, help="redo the picture of card N only")
    featured.add_argument("--picture", help="with --change: the picture the user chose")
    featured.add_argument("--lang", default="ko", help="language of the profile (share picture of that language)")
    add("photos", photo_sheet.command, "one numbered sheet of photo candidates; post then takes pick 3,1,5").add_argument("files", nargs="+")
    starting = add("start", start.command, "what is already saved and the next step, from files only (no page load)")
    starting.add_argument("--lang", default="ko")
    profiler = add("profile", profile_commands.profile_command, "score a profile snapshot against its own level (beginner, junior, senior)")
    profiler.add_argument("action", choices=["check", "text-plan", "text-check", "entries", "apply", "read", "set"])
    profiler.add_argument("--out", help="read: private folder for profile.json, page copies and pictures")
    profiler.add_argument("--max-loads", type=int, help="read: page load budget")
    profiler.add_argument("--names", help='set: JSON {"featured": {"title": "label on the form"}} when a field was not recognised')
    profiler.add_argument("--retry", type=int, help="set: enter item N again after you saw that it is not on the profile")
    profiler.add_argument("--plan", help="set: JSON {entries:[{section, values}]} (or {banner, cards}); shows it and its code. apply: plan file (JSON entries, a `brag plan` result with post_text, or a `profile entries` plan); prints the preview and its code")
    profiler.add_argument("--confirm", help="set, apply: confirm_code of the plan the user approved")
    profiler.add_argument("--resume", action="store_true", help="set, apply: go on from the saved plan after a stop")
    profiler.add_argument("--undo", action="store_true", help="set, apply: plan that puts the last changed texts back; needs its own --confirm")
    profiler.add_argument("--approved", action="store_true", help="apply: plan from the list the user approved (recommend final)")
    profiler.add_argument("--stop-after", type=int, help="apply: stop after entry N (a planned stop; --resume goes on)")
    profiler.add_argument("--resolve", help="apply: N:done or N:retry for an entry whose result was unknown")
    profiler.add_argument("--input", default="-", help="JSON snapshot of the profile; - for stdin")
    profiler.add_argument("--level", choices=["beginner", "junior", "senior"], help="the level the user confirmed (else detected)")
    profiler.add_argument("--lang", choices=["en", "ko"], default="en", help="language of the gaps and questions")
    form = add("form", lambda args: view_commands.mark_untrusted(form_session.command(args), view_commands.FORM_CONTENT_KEYS, view_commands.FORM_PLAIN_KEYS), "enter any profile section through LinkedIn's own form: open, fill, show, save after a yes")
    form.add_argument("action", choices=["open", "fill", "press", "look", "save", "undo", "remove"])
    form.add_argument("name", nargs="?", type=unmarked, help=f"open: {', '.join(form_session.sections()['sections'])}; press: the button's name")
    form.add_argument("--entry", type=unmarked, help="open: id or exact name of one existing entry to change; without it a new entry")
    form.add_argument("--values", help='fill: JSON file or - for stdin: {"field id or label": "text" | true | {"text", "pick"} | "file path"}')
    form.add_argument("--button", type=unmarked, help="fill: the button that saves, when save_button is empty or wrong")
    form.add_argument("--nth", type=int, help="press: which one, when several buttons have the same name")
    form.add_argument("--file", help="open banner: the picture to put in; press: file for the picker this button opens")
    form.add_argument("--confirm", help="save, remove: confirm_code of what the user said yes to")
    nearby = add("local", local_projects.local_command, "read the user's own work in folders they name: manifests, README and git history only")
    nearby.add_argument("action", choices=["connect", "list", "forget"])
    nearby.add_argument("folder", nargs="?", help="folder the user named")
    nearby.add_argument("--include", action="append", default=[], help="connect: a project that needed a yes and got it (repeatable)")
    guide = add("next", next_gap.next_command, "the one most valuable thing to add now, with what was found for it; remembers skip, later, none, done")
    guide.add_argument("--input", default="-", help="JSON snapshot of the profile (as for profile check); - for stdin")
    guide.add_argument("--facts", help="projects.json from `projects rank`")
    guide.add_argument("--answer", choices=list(next_gap.ANSWERS), help="the user's answer to the item given by --id")
    guide.add_argument("--words", help="the user's own words, kept as a note")
    guide.add_argument("--id")
    guide.add_argument("--level", choices=["beginner", "junior", "senior"])
    guide.add_argument("--lang", choices=["en", "ko"], default="en")
    advice = add("recommend", recommend.recommend_command, "recommendations for the whole profile; the user decides each; nothing is written")
    advice.add_argument("action", nargs="?", choices=["draft", "decide", "more", "final"])
    advice.add_argument("--input", default="-", help="profile.json from `profile read` (or a snapshot); - for stdin")
    advice.add_argument("--facts", help="projects.json from `projects rank`")
    advice.add_argument("--id")
    advice.add_argument("--answer", help="the person's words: 네, 네 2, 고칠래, 빼, 그대로, 나중에 / yes, change, no, later")
    advice.add_argument("--value", action="append", help="draft or change: the new text; repeat for a second version")
    advice.add_argument("--level", choices=["beginner", "junior", "senior"])
    advice.add_argument("--lang", choices=["en", "ko"], default="en")
    advice.add_argument("--source", action="append", help="draft: where a claim without a number comes from, shown to the person")
    advice.add_argument("--said", action="append", help="draft: the person's own words or a private source behind a number; asked before shown")
    advice.add_argument("--wish-public", action="store_true", help="draft: the person said yes to showing the job wish")
    opener = add("links", links_check.links_command, "open each proposed link without sign-in: title and status")
    opener.add_argument("action", choices=["check"])
    opener.add_argument("--url", action="append", required=True)
    checker = add("check", writing_commands.draft_check, "flag a draft that breaks the writing rules")
    checker.add_argument("--input", default="-")
    checker.add_argument("--said", help="the person's own words; what they wrote is never flagged")
    setup = add("setup", install.command, "create the environment with Playwright and the keychain library (once); asks first")
    setup.add_argument("--heic", action="store_true", help="Windows: add what converts iPhone HEIC photos")
    setup.add_argument("--yes", action="store_true", help="the user said yes to what setup names")
    secret = add("cred", creds.command, "store a sign-in in the system keychain; the password is never an argument")
    secret.add_argument("action", choices=["set", "check", "remove"])
    secret.add_argument("name")
    secret.add_argument("--from-file", help='JSON {"user": ..., "password": ...}; deleted after reading')
    hub = add("github", projects_commands.github_command, "connect the user's own GitHub sign-in (read only)")
    hub.add_argument("action", choices=["connect"])
    hub.add_argument("--token", action="store_true", help="the user types a token, hidden, in their own terminal")
    projects = add("projects", projects_commands.projects_command, "facts about the user's repositories: scan, rank, new, shots, exclude")
    projects.add_argument("action", choices=["scan", "rank", "new", "shots", "exclude"])
    projects.add_argument("pattern", nargs="?", help="exclude: repository name or owner/name pattern")
    projects.add_argument("--out", help="folder for scan.json and projects.json")
    projects.add_argument("--scan", help="rank: the scan.json to rank")
    projects.add_argument("--user", help="scan: GitHub account name (public data when there is no sign-in)")
    projects.add_argument("--repo", action="append", help="scan: a repository the user named (owner/name or address); repeat for more")
    projects.add_argument("--clones", help="scan: a folder of local git clones the user named")
    projects.add_argument("--fresh", action="store_true", help="scan: do not use the one-hour cache; shots: take every picture again")
    projects.add_argument("--only", help="shots: one project name (owner/name or name)")
    projects.add_argument("--lang", choices=["en", "ko"], default="en", help="rank: language of the reasons")
    projects.add_argument("--top", type=int, default=15, help="rank: rows in the answer")
    reset = add("signin", install.reset_signin, "forget a failed automatic sign-in after fixing the credential")
    reset.add_argument("action", choices=["reset"])
    return parser


def run(argv: list) -> dict:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except creds.CredentialError as error:
        return {"ok": False, "code": error.code, "error": str(error), "next": error.next_step}
    except (drafts.DraftError, recipes.RecipeError, store.SettingError) as error:
        return {"ok": False, "code": "bad_input", "error": str(error)}
    except store.BusyError as error:
        return {"ok": False, "code": "busy", "error": str(error), "next": "wait for the other action to finish"}
    except browser.BrowserError as error:
        return {"ok": False, "code": error.code, "error": str(error), "next": error.next_step}
    except input_text.InputError as error:
        return {"ok": False, "code": "bad_input", "error": str(error)}
    except system.HeicSupportMissing as error:
        return install.heic_question(str(error))
    except json.JSONDecodeError as error:
        is_empty = not error.doc.strip()
        return {"ok": False, "code": "bad_input", "error": "no input was given" if is_empty else f"not a JSON object: {error}",
                "next": "pipe one JSON object to stdin (`--input -`); shapes: references/profile.md and posts.md"}
    except OSError as error:
        return {"ok": False, "code": "bad_input", "error": str(error)}
    except ModuleNotFoundError as error:  # 예전에 설치한 환경에 나중에 생긴 패키지가 없음
        return {"ok": False, "code": "setup_needed", "error": f"{error.name} is not installed for pro-linkku; nothing was done",
                "next": "setup, then the same command again"}
    except Exception as error:  # 화면 읽기 실패 등: traceback 대신 JSON (눌렸는지는 알 수 없음)
        return unexpected_failure(error)


def unexpected_failure(error: Exception) -> dict:
    """Anything not foreseen > one JSON answer; a press may or may not have happened, so it is never claimed either way"""
    is_page_failure = type(error).__module__.startswith("playwright")
    first_line = (str(error).strip().splitlines() or [type(error).__name__])[0]
    return {"ok": False, "code": "page_failed" if is_page_failure else "unexpected_error",
            "error": f"{type(error).__name__}: {first_line}",
            "next": ("check the connection, then `status`; " if is_page_failure else "")
            + "if this was a post or a save, look at LinkedIn first and do not send it again before that"}


def main(argv: list | None = None) -> int:
    argv, output_fields = split_output_options(sys.argv[1:] if argv is None else argv)
    is_brief = "--brief" in argv
    argv = [token for token in argv if token != "--brief"]
    started = time.monotonic()
    try:
        payload = run(argv)
    except BadArgumentsExit as error:
        payload = bad_args_response(error)
    payload = phone.with_attachments(argv[0] if argv else "", payload)
    payload.setdefault("ok", True)
    payload.setdefault("code", "ok" if payload["ok"] else "error")
    payload["summary"] = payload.get("summary") or payload.get("error") or "done"
    payload.setdefault("next", None)
    if paths.home_note():
        payload["home_note"] = paths.home_note()
    payload.setdefault("seconds", round(time.monotonic() - started, 1))
    seconds, page_loads = payload["seconds"], payload.get("page_loads")
    if output_fields is not None and payload["ok"]:
        text, is_found = render_fields(payload, output_fields)
    else:
        if is_brief:
            payload = {key: value for key, value in payload.items() if key in BRIEF_KEYS}
        text, is_found = json.dumps(payload, ensure_ascii=False, default=str), True
    # 기록 실패가 명령 결과를 가리지 않게
    try:
        words = [token for token in argv[:2] if not token.startswith("-") and token.replace("-", "").isalpha()]
        history.log_time(" ".join(words), seconds, len(text.encode("utf-8")), page_loads)
    except OSError:
        pass
    sys.stdout.write(text + "\n")
    return 0 if payload["ok"] and is_found else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())

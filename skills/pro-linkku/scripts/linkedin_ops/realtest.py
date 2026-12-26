"""Real-account test mode: baseline first, only what the test created is removed (by exact id), final comparison.
All records stay in {home}/work/realtest; the baseline holds ids and hashes, never post or profile text"""
from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path

from linkedin_ops import browser, load_guard, paths, recipes, store
from linkedin_ops.screen_words import SELF_CHANGING_SECTIONS

TEST_TEXT_PREFIX = "pro-linkku test "  # every test post starts with this and holds no mention or tag
POSTS_URL = "/in/me/recent-activity/all/"
PROFILE_URL = "/in/me/"
COMPOSER_URL = "/feed/"
READ_LIMIT = 500
CHOICE_PARAMS = ("visibility", "comments")
FIND_TRIES = 6  # a new post can take a moment to show up in the own list
FIND_PAUSE_SECONDS = 10
LOADS_FOR_ONE_TEST = 30  # 기준 저장, 게시, 삭제, 비교까지 여는 페이지 수 + 여유


def _state_file():
    return paths.work_dir("realtest", "state.json")


def load() -> dict | None:
    return store.read_json(_state_file(), None)


def _save(state: dict) -> None:
    store.write_json(_state_file(), state)


def _hash(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()[:16]


def _fail(code: str, message: str, **extra) -> dict:
    return {"ok": False, "code": code, "error": message, **extra}


def _read(kind: str, url: str, **extra) -> dict:
    return browser.run_engine({"mode": "read", "kind": kind, "url": url, "limit": READ_LIMIT, **extra})


def _composer_plan(restore: dict | None = None) -> dict:
    steps = recipes.load("post")["steps"]
    return {"steps": [steps[0]] + [step for step in steps if step["do"] == "choose"], "restore": restore}


def snapshot(composer: dict | None = None, profile_url: str = PROFILE_URL) -> dict:
    """Everything the comparison looks at, read-only; an incomplete read is an error, not a smaller snapshot"""
    posts = _read("posts", POSTS_URL, want_all=True)
    if not posts.get("ok"):
        return posts
    if not posts.get("is_complete"):
        return _fail("baseline_incomplete", "the list of own posts did not reach its end; no complete baseline")
    sections = _read("profile-sections", profile_url)
    composer = composer or _read("composer", COMPOSER_URL, **_composer_plan())  # a restore just read it
    reads = {"honors": _read("honors", "/in/me/details/honors/"),
             "certifications": _read("certifications", "/in/me/details/certifications/")}
    for result in (sections, composer, *reads.values()):
        if not result.get("ok"):
            return result
    if any(composer.get(name) is None for name in CHOICE_PARAMS):
        return _fail("baseline_incomplete", "the composer's remembered audience could not be read")
    return {"ok": True,
            "posts": {row["activity"]: _hash(row["text"]) for row in posts["posts"]},
            "sections": {row["name"]: row["hash"] for row in sections["sections"]},
            "entries": {kind: {row["id"]: _hash(row["text"]) for row in data["entries"]} for kind, data in reads.items()},
            "composer": {name: composer[name] for name in CHOICE_PARAMS}}


def _owner_approved(args) -> dict:
    """Texts and images the owner chose for real posts (hashes only): exactly these may be posted besides the test prefix"""
    texts = [_hash(Path(name).expanduser().read_text(encoding="utf-8")) for name in (getattr(args, "allow_text", None) or [])]
    images = [hashlib.sha256(Path(name).expanduser().read_bytes()).hexdigest() for name in (getattr(args, "allow_image", None) or [])]
    return {"texts": texts, "images": images}


def start(args) -> dict:
    if load() and load()["status"] != "finished":
        return _fail("realtest_active", "a test is already running", next="realtest status")
    left = load_guard.loads_left()
    if left < LOADS_FOR_ONE_TEST and not recipes.is_local_site():  # 올린 뒤 못 지우는 일 방지
        return _fail("not_enough_page_loads", f"{left} page loads left today; one test with its clean-up needs {LOADS_FOR_ONE_TEST}",
                     next=f"start again after {load_guard.loads_back_at(LOADS_FOR_ONE_TEST)}")
    with store.single_action_lock():
        base = snapshot()
    if not base.get("ok"):
        return {**base, "next": "no test post is allowed without a complete baseline"}
    _save({"status": "active", "taken": time.time(), "baseline": {k: v for k, v in base.items() if k != "ok"},
           "created": [], "deleted": [], "approved": _owner_approved(args)})
    return {"summary": "baseline saved; test posts are now limited to one connections-only post at a time",
            "posts": len(base["posts"]), "sections": len(base["sections"]), "composer": base["composer"],
            "next": f"prepare a post whose text starts with {TEST_TEXT_PREFIX!r}; after the tests run `realtest finish`"}


def status(args) -> dict:
    state = load()
    if not state:
        return {"summary": "no test is running", "next": "realtest start"}
    return {"status": state["status"], "is_waiting_for_id": bool(state.get("pending")), "created": [c["activity"] for c in state["created"]],
            "deleted": state["deleted"], "baseline_posts": len(state["baseline"]["posts"])}


def refusal_for(draft: dict) -> dict | None:
    """While a test runs only a connections-only test post, and the deletion of that exact post, may go through"""
    state = load()
    if not state or state["status"] == "finished":
        return None
    action, values = draft["action"], draft["values"]
    open_posts = [c for c in state["created"] if c["activity"] not in state["deleted"]]
    if state["status"] == "blocked" and action != "post-delete":  # removing one's own test post stays possible
        return _fail("realtest_blocked", "the last comparison found a difference; all real-account work is stopped",
                     next="tell the lead; do not repair by guessing")
    if action == "post":
        if values.get("visibility") != "connections" or values.get("comments") != "connections":
            return _fail("realtest_refused", "a test post is connections only (visibility and comments)")
        approved = state.get("approved", {})
        is_approved_text = _hash(values["text"]) in approved.get("texts", [])
        if draft.get("image") and draft.get("image_hash") not in approved.get("images", []):
            return _fail("realtest_refused", "an image is posted only when its file was named with --allow-image at start")
        if "@" in values["text"] or not (is_approved_text or values["text"].startswith(TEST_TEXT_PREFIX)):
            return _fail("realtest_refused", f"a test post has no mention and starts with {TEST_TEXT_PREFIX!r} "
                                             "or is a text named with --allow-text at start")
        if state.get("pending"):
            return _fail("realtest_refused", "the last test post has no saved id yet", next="realtest find")
        if open_posts:
            return _fail("realtest_refused", "one test post at a time: delete the last one first",
                         next=f"post-delete {open_posts[0]['activity']}")
        return None
    if action == "post-delete":
        mine = next((c for c in open_posts if c["activity"] == values["activity"]), None)
        if mine is None:
            return _fail("realtest_refused", "that post was not created by this test; it is not deleted")
        if values["quote"] not in mine["text"]:
            return _fail("realtest_refused", "the quote is not from the saved test post")
        return None
    return _fail("realtest_refused", f"{action} is not tested on the real account; use the fixture site")


def remember_pending(draft: dict) -> None:
    """Saved before the final press: a post whose result is lost can still be found and removed"""
    state = load()
    if not state or state["status"] == "finished" or draft["action"] != "post":
        return
    state["pending"] = " ".join(draft["values"]["text"].split())[:200]
    _save(state)


def forget_pending() -> None:
    state = load()
    if state and state.pop("pending", None):
        _save(state)


def record_created(post_url: str | None = None) -> dict | None:
    """The new post's id is the one own post that is new and holds the test text; unknown means no delete by guess
    post_url: address `submit` already read back with the same text"""
    state = load()
    wanted = state.get("pending") if state else None  # no test running: nothing to record
    if not wanted:
        return None
    known = set(state["baseline"]["posts"]) | {c["activity"] for c in state["created"]}
    number = (re.search(r"activity:(\d+)", post_url or "") or [None, None])[1]
    fresh = [{"activity": number}] if number and number not in known else []
    for attempt in range(0 if fresh else FIND_TRIES):
        if attempt:
            time.sleep(FIND_PAUSE_SECONDS if not recipes.is_local_site() else 1)
        posts = _read("posts", POSTS_URL, want_all=True)
        fresh = [row for row in posts.get("posts", []) if row["activity"] not in known and row["text"][:200] == wanted]
        if fresh:
            break
    if len(fresh) != 1:
        return _fail("created_unknown", f"{len(fresh)} new posts hold the test text; no id saved", next="realtest find")
    state["created"].append({"activity": fresh[0]["activity"], "text": wanted})
    del state["pending"]
    _save(state)
    return None


def find(args) -> dict:
    state = load()
    if not state or not state.get("pending"):
        return {"summary": "no test post is waiting for its id", "next": "realtest status"}
    with store.single_action_lock():
        unknown = record_created()
    return unknown or {"summary": "id saved", "created": [c["activity"] for c in load()["created"]]}


def is_cleanup(draft: dict) -> bool:
    """The delete of the running test's own post is never held back by pacing"""
    state = load()
    return bool(state and state["status"] != "finished" and draft["action"] == "post-delete"
                and draft["values"]["activity"] in [c["activity"] for c in state["created"]])


def record_deleted(draft: dict) -> None:
    state = load()
    state["deleted"].append(draft["values"]["activity"])
    _save(state)


def differences(before: dict, now: dict) -> list[str]:
    """Names only (ids, section names), never content"""
    rows = []
    for kind in ("posts", "sections"):
        for key in sorted(set(before[kind]) | set(now[kind])):
            if kind == "sections" and key in SELF_CHANGING_SECTIONS:
                continue
            if key not in now[kind]:
                rows.append(f"{kind}: {key} is gone")
            elif key not in before[kind]:
                rows.append(f"{kind}: {key} is new")
            elif before[kind][key] != now[kind][key]:
                rows.append(f"{kind}: {key} changed")
    for kind in before["entries"]:
        for key in sorted(set(before["entries"][kind]) | set(now["entries"][kind])):
            if before["entries"][kind].get(key) != now["entries"][kind].get(key):
                rows.append(f"{kind}: entry {key} differs")
    for name in CHOICE_PARAMS:
        if before["composer"][name] != now["composer"][name]:
            rows.append(f"composer {name}: {before['composer'][name]} -> {now['composer'][name]}")
    return rows


def finish(args) -> dict:
    """Put the composer's audience back, read everything again and compare with the baseline"""
    state = load()
    if not state or state["status"] == "finished":
        return _fail("realtest_inactive", "no test is running", next="realtest start")
    with store.single_action_lock():
        restored = _read("composer", COMPOSER_URL, **_composer_plan(state["baseline"]["composer"]))
        now = snapshot()
    if not now.get("ok"):
        state["status"] = "blocked"
        _save(state)
        return {**now, "next": "tell the lead; the comparison could not be completed"}
    leftovers = [c["activity"] for c in state["created"] if c["activity"] in now["posts"]]
    rows = [f"test post {activity} still exists" for activity in leftovers] + differences(state["baseline"], now)
    if not restored.get("ok"):
        rows.append(f"composer restore failed: {restored.get('code')}")
    state["status"] = "finished" if not rows else "blocked"
    _save(state)
    if rows:
        return _fail("baseline_differs", f"{len(rows)} difference(s) from the baseline", differences=rows,
                     next="stop all real-account work and tell the lead; do not repair it by guessing")
    return {"summary": "identical", "identical": True, "created": len(state["created"]), "deleted": len(state["deleted"])}


def command(args) -> dict:
    return {"start": start, "status": status, "find": find, "finish": finish}[args.action](args)

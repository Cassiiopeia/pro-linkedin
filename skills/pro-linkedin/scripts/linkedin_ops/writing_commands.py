"""CLI handlers of the writing side: sources, backlog, series, calendar, voice and draft check"""
from __future__ import annotations

import sys

from linkedin_ops import adcheck, audience, backlog, memory, nudge, own_voice, post_kinds, sources, store, writing

LIST_OPTIONS = ("sources", "note_folders", "blocked_words", "company_folders", "disclosure")


def setup(args) -> dict:
    chosen = backlog.load("writing_options", {})
    if args.action == "show":
        return {"options": backlog.options(), "available_sources": sorted(sources.SOURCES),
                "next": "writing set --key sources --value github,sessions"}
    key, value = args.key, args.value
    if key == "themes":
        name, _, words = (value or "").partition("=")
        themes = chosen.get("themes", {})
        themes.pop(name, None) if args.action == "unset" else themes.update(
            {name: [w.strip() for w in words.split(",") if w.strip()]})
        chosen["themes"] = themes
    elif key in LIST_OPTIONS:
        items = [v.strip() for v in (value or "").split("|" if key == "disclosure" else ",") if v.strip()]
        chosen[key] = [] if args.action == "unset" else items
    elif key in ("days", "per_week"):
        if args.action == "set" and not str(value).isdigit():
            raise store.SettingError(f"{key} takes a number")
        chosen.pop(key, None) if args.action == "unset" else chosen.update({key: int(value)})
    elif key in ("github_user", "include_private"):
        chosen.pop(key, None) if args.action == "unset" else chosen.update(
            {key: value == "on" if key == "include_private" else value})
    else:
        raise store.SettingError("unknown key; see writing show")
    backlog.save("writing_options", chosen)
    return {"options": backlog.options(), "summary": f"{key} saved"}


def topics(args) -> dict:
    chosen = backlog.options()
    if args.action == "refresh":
        names = args.sources.split(",") if args.sources else chosen["sources"]
        if not names:
            return {"ok": False, "code": "no_sources", "error": "no sources are chosen; all are optional and off",
                    "next": "ask the user, then writing set --key sources --value github,sessions"}
        return {**backlog.refresh(names, args.days or chosen["days"]), "next": "topics list"}
    if args.action == "add":
        if not args.title:
            raise store.SettingError("topics add needs --title (a fact the user told)")
        item = sources.topic("told", args.title, args.date or "")
        added = backlog.add([item])
        row = next(r for r in backlog.listed(limit=10_000) if r["title"] == item["title"])
        if args.category:
            row = backlog.change(row["id"], category=args.category)
        return {"added": added, "topic": row}
    if args.action == "nudge":
        # 상태·켜기·끄기·빼기·허락은 --status, 일 하나 판단은 --title + --category
        if args.status in nudge.CONTROL_VALUES:
            return nudge.control(args.status, args.category or "", args.repo or "")
        if not (args.title and args.category):
            raise store.SettingError("topics nudge needs --title (what just finished) and --category, or --status on|off|mute|allow|status")
        return nudge.nudge(args.title, args.category, args.repo or "", args.is_private, args.session or "")
    if args.action == "set":
        row = backlog.change(args.id, status=args.status, category=args.category, theme=args.theme,
                             later_reason=args.reason, later_missing=args.missing, later_text=args.text,
                             **(backlog.kept_draft(args.id, args.draft) if args.draft else {}))
        return {"topic": row}
    rows = backlog.listed(args.category or "", args.theme or "", args.series or "", args.status or "", args.limit)
    # 글 종류 6개 + 글쓴이 성향 + 추천 (모든 주제 기준, 목록 필터와 무관)
    everything = backlog.listed(limit=10_000)
    writer = post_kinds.writer_type(everything, memory.recall(limit=memory.MAX_ENTRIES))
    return {"topics": [{**row, "kind": post_kinds.kind_of(row)} for row in rows], "total": len(backlog.load("backlog", {})),
            "kinds": {name: {"label": data["label"], "occasion": data["occasion"], "must_have": data["must_have"], "length": data["length"]}
                      for name, data in post_kinds.kinds().items()},
            "recommendation": post_kinds.recommend(everything, writer), "later": post_kinds.later_items(everything),
            "company_check": backlog.COMPANY_CHECK if any(r["is_company"] for r in rows) else [],
            "disclosure_rules": chosen["disclosure"],
            "playbook": {name: audience.playbook()["categories"].get(name) for name in {r["category"] for r in rows[:5]}}}


def series(args) -> dict:
    if args.action == "add":
        if not args.name or not args.ids:
            raise store.SettingError("series add needs --name and --ids")
        return {"episodes": backlog.make_series(args.name, args.ids.split(","))}
    per_week = args.per_week or backlog.options()["per_week"]
    slots = backlog.calendar(args.weeks, per_week)
    due = [s for s in slots if (s["status"] != "ready")][:1]
    return {"calendar": slots, "per_week": per_week, "next_to_write": due[0] if due else None,
            "next": "write the draft, then draft check" if due else "series add"}


def voice(args) -> dict:
    if args.action == "show":
        return {"voice": writing.voice(), "playbook_common": audience.playbook()["common"], **own_voice.shown()}
    if args.action in ("learn", "forget"):
        return own_voice.command(args)
    return {"voice": writing.change_voice(args.key, args.value or "", args.action == "unset")}


def draft_check(args) -> dict:
    text = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    flags = writing.check(text, said=args.said or "")
    ad_check = adcheck.check_text(text)
    if ad_check["is_ad_like"]:
        flags.append({"rule": "sounds_like_an_ad", "found": ", ".join(hit["rule"] for hit in ad_check["hits"])})
    return {"flags": flags, "ad_check": ad_check, "characters": len(text), "rules": writing.voice()["rules"], "learned": memory.recall(limit=10),
            "summary": "no rule broken" if not flags else f"{len(flags)} point(s) to fix before showing"}

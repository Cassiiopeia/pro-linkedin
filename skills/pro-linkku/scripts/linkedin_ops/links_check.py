"""links check: each link opened signed out with GET > ok | dead | unknown; no shortener, tracking parameters removed
dead = the server says it is gone (404, 410). A timeout or any other failure is unknown, never dead"""
from __future__ import annotations

import html
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from linkedin_ops import card_pictures, projects_shots

SHORTENER_HOSTS = ("bit.ly", "t.co", "tinyurl.com", "goo.gl", "ow.ly", "buff.ly", "rebrand.ly", "me2.do", "han.gl", "vo.la", "lnkd.in")
TRACKING_PARAMETERS = re.compile(r"^(utm_\w+|fbclid|gclid|igshid|mc_cid|mc_eid|ref|ref_src)$", re.IGNORECASE)
TITLE_PATTERN = re.compile(r"<title[^>]*>([^<]*)</title>", re.IGNORECASE)
GONE_STATUSES = (404, 410)
PAGE_BYTES = 2_500_000  # Play 상세 페이지는 제목이 1MB 뒤에 있음


def without_tracking(url: str) -> str:
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not TRACKING_PARAMETERS.match(k)]
    return urlunsplit(parts._replace(query=urlencode(query)))


def check(url: str) -> dict:
    """{url, state: ok|dead|unknown|refused, title, picture (share image, may be empty) | reason}"""
    clean = without_tracking(url)
    if (urlsplit(clean).hostname or "").removeprefix("www.") in SHORTENER_HOSTS:
        return {"url": clean, "state": "refused", "reason": "a shortened link hides where it goes; give the full address"}
    try:
        body, final = projects_shots.open_url(clean, PAGE_BYTES)
    except OSError as error:
        state = "dead" if getattr(error, "code", None) in GONE_STATUSES else "unknown"
        return {"url": clean, "state": state, "reason": str(error)[:160]}
    title = TITLE_PATTERN.search(body.decode("utf-8", "replace"))
    return {"url": clean, "state": "ok", "title": html.unescape(title.group(1)).strip()[:120] if title else "",
            "picture": card_pictures.page_picture(card_pictures.read_tags(body), final)}


def links_command(args) -> dict:
    rows = [check(url) for url in args.url]
    opened = sum(row["state"] == "ok" for row in rows)
    return {"ok": True, "links": rows, "summary": f"{opened} of {len(rows)} links open",
            "next": "propose only links that open; say in one sentence what a visitor sees there; `picture` is the share image the card would take"}

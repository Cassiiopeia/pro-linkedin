"""profile read: the user's own profile into a private folder; nothing is pressed, typed or signed in"""
from __future__ import annotations

from urllib.parse import unquote
import base64
import json
import os
import random
import time
from pathlib import Path

from linkedin_ops import browser, profile_sections, recipes, store, view_commands
from linkedin_ops.screen_words import ABOUT_NAMES, CARD_KINDS, COUNT_LINE, CUT_OFF_WORDS

PROFILE_RUN_TIMEOUT_SECONDS = 300  # 프로필 읽기 실행 상한
LOCAL_SITE_GAP_SECONDS = 0.2  # 로컬 시험 사이트의 화면 간격
LOADS_PER_PAGE_MARGIN = 2  # one page is one load, two when the site answers with a redirect
# 읽는 순서 = 상한에 걸려도 중요한 칸이 먼저
DETAIL_PAGES = tuple(profile_sections.TABLE)
SECTION_NAMES = {page: section.headings for page, section in profile_sections.TABLE.items()}
GAP_SECONDS = (0.8, 1.6)  # 화면 사이 간격: 화면이 다 뜬 뒤의 짧은 쉼


def _private(path: Path, data: bytes) -> str:
    path.write_bytes(data)
    os.chmod(path, 0o600)
    return str(path)


def _own_sections(name: str) -> list[str]:
    """Headings a picture may show: every known own section on the profile page, only its own on a detail page"""
    if name in SECTION_NAMES:
        return list(SECTION_NAMES[name])
    return sorted({*ABOUT_NAMES, *(heading for headings in SECTION_NAMES.values() for heading in headings)})


def _page(url: str, folder: Path, name: str, want_images: bool) -> dict:
    picture = folder / f"{name}.png"
    picture.unlink(missing_ok=True)  # 지난번 사진이 이번 것처럼 남지 않게
    result = browser.run_engine({"mode": "read", "kind": "profile-page", "url": url, "limit": 0, "want_images": want_images,
                                 "is_signin_allowed": False, "screenshot": str(picture),
                                 "own_sections": _own_sections(name), "has_top_card": name == "profile"}, timeout=PROFILE_RUN_TIMEOUT_SECONDS)
    if result.get("ok"):
        for image, encoded in result.pop("files").items():
            _private(folder / f"{image}.img", base64.b64decode(encoded))
        dump = result["dump"]
        _private(folder / f"{name}.html", dump.pop("html").encode("utf-8"))
        if picture.exists():
            os.chmod(picture, 0o600)
    return result


def _about(sections: list[dict]) -> str:
    found = next((s["text"] for s in sections if s["name"].strip().lower() in ABOUT_NAMES), "")
    return found.split("\n", 1)[1].strip() if "\n" in found else ""


def _contact_links(slug: str) -> dict:
    """연락처 창 1회: 화면 저장과 캡처 없이 링크 주소만 받음"""
    return browser.run_engine({"mode": "read", "kind": "contact-links", "url": f"/in/{slug}/overlay/contact-info/", "limit": 0,
                               "is_signin_allowed": False}, timeout=PROFILE_RUN_TIMEOUT_SECONDS)


def headline_of(top: list[str]) -> str:
    """이름 다음 줄. 팔로워·1촌 수 줄이면 읽지 못한 것으로"""
    line = top[1] if len(top) > 1 else ""
    return "" if COUNT_LINE.match(line) else line


def entries_of(section: dict, name: str) -> tuple[list[str], bool]:
    """(entries, can they be told apart). No list on the page > the section's text as one entry, never 0 entries"""
    if section["items"]:
        return section["items"], True
    lines = [line.strip() for line in section["text"].split("\n") if line.strip()]
    while lines and lines[0].lower() in SECTION_NAMES[name]:
        lines.pop(0)
    lines = [line for line in lines if not any(word in line.lower() for word in CUT_OFF_WORDS)]
    return (["\n".join(lines)], False) if lines else ([], True)


# page name > section name of `profile check` and `next`
CHECK_SECTIONS = {page: section.check_name for page, section in profile_sections.TABLE.items()}


def snapshot_of(profile: dict) -> dict:
    """Read pages > the snapshot `profile check`, `next` and `recommend` take"""
    def rows(name: str) -> list[str]:
        return [item.strip() for item in profile["details"].get(name, {}).get("items", []) if item.strip()]

    def titles(name: str) -> list[str]:
        return [row.split("\n")[0].strip() for row in rows(name)]

    contact = {"contact_links": profile["contact_links"]} if "contact_links" in profile else {}
    featured = [_card_title(row) for row in rows("featured")]
    # 못 읽은 추천 칸은 개수 0 으로 말하지 않음
    pinned = {} if profile.get("sections", {}).get("featured") == "not_read" else {"featured": featured, "featured_count": len(featured)}
    unread = [CHECK_SECTIONS[name] for name, state in profile.get("sections", {}).items() if state == "not_read" and name in CHECK_SECTIONS]
    return {**contact, **pinned, **({"not_read": unread} if unread else {}), "education": titles("education"), "headline": profile["headline_guess"], "about": profile["about"], "has_custom_photo": profile["has_photo"],
            "has_custom_banner": profile["has_banner"], "skills": titles("skills"),
            "experience": [{"lines": row.split("\n")} for row in rows("experience")],
            "projects": [{"name": t} for t in titles("projects")], "awards": [{"title": t} for t in titles("honors")],
            "education_count": len(titles("education")), "certification_count": len(titles("certifications"))}


def _card_title(card: str) -> str:
    lines = [line.strip() for line in card.split("\n") if line.strip()]
    return lines[1] if len(lines) > 1 and lines[0].lower() in CARD_KINDS else lines[0]


def _entries(profile: dict, section: dict, name: str) -> list[str]:
    items, is_split = entries_of(section, name)
    if not is_split:
        profile["not_split"].append(name)
    return items


def _detail_section(dump: dict, name: str) -> dict:
    """Entries of a detail page; without a list only the section with the page's own title, never the whole page's text"""
    named = next((s for s in dump["sections"] if s["name"].strip().lower() in SECTION_NAMES[name]), None)
    return {"items": dump["items"], "text": named["text"] if named else ""}


def read_profile(out: str, max_loads: int | None = None) -> dict:
    """Profile page first, then the detail pages; stops at a check, a sign-in page or the load budget"""
    started = time.time()
    max_loads = max_loads or store.limit_value("profile_read_loads")
    folder = Path(out).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    os.chmod(folder, 0o700)
    first = _page("/in/me/", folder, "profile", True)
    if not first.get("ok"):
        return {**first, "next": "nothing was pressed; report this and stop"}
    loads, slug = first["page_loads"], unquote(first["url_path"].strip("/").split("/")[-1])
    dump = first["dump"]
    card = next((s["text"] for s in dump["sections"] if s["text"]), dump["text"])  # first section with own text: the top card
    top = [line.strip() for line in card.split("\n") if line.strip()]
    profile = {"read_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "account": slug, "sections": {}, "top_card_lines": top, "headline_guess": headline_of(top),
               "about": _about(dump["sections"]), "has_photo": (folder / "photo.img").exists(),
               "has_banner": (folder / "banner.img").exists(), "profile_page": {k: dump[k] for k in ("text", "sections", "items")},
               "details": {}, "not_read": [], "not_split": []}
    found = {name: next((s for s in dump["sections"] if s["name"].strip().lower() in words), None) for name, words in SECTION_NAMES.items()}
    stopped, left_out = None, list(first.get("left_out", []))
    contact = _contact_links(slug) if loads + LOADS_PER_PAGE_MARGIN <= max_loads else {}
    loads += contact.get("page_loads", 0)
    if contact.get("ok"):
        profile["sections"]["contact"], profile["contact_links"] = "read" if contact["links"] else "empty", contact["links"]
    else:
        profile["sections"]["contact"] = "not_read"
        profile["not_read"].append("contact")
    for name in DETAIL_PAGES:
        section = found[name]
        # 첫 화면에 안 보이는 칸은 늦게 뜨는 것일 수 있음: 전용 목록을 연 뒤에만 empty
        # 추천 칸은 첫 화면에 일부만 뜸: 전용 목록을 열고, 안 열리면 카드 줄을 씀
        if section and name != "featured" and not any(word in section["text"].lower() for word in CUT_OFF_WORDS):
            items = _entries(profile, section, name)
            if items:
                profile["sections"][name], profile["details"][name] = "read", {"text": section["text"], "items": items, "is_complete": True}
            else:  # 제목만 있고 항목이 없음: 빈 칸이 아니라 못 읽음
                profile["sections"][name] = "not_read"
                profile["not_read"].append(name)
            continue
        if stopped or loads + LOADS_PER_PAGE_MARGIN > max_loads:
            profile["sections"][name] = "not_read"
            profile["not_read"].append(name)
            continue
        time.sleep(random.uniform(*GAP_SECONDS) if not recipes.is_local_site() else LOCAL_SITE_GAP_SECONDS)
        result = _page(f"/in/{slug}/details/{name}/", folder, name, False)
        loads += result.get("page_loads", 0)
        left_out += result.get("left_out", [])
        if not result.get("ok"):
            stopped = result
            profile["sections"][name] = "not_read"
            profile["not_read"].append(name)
            continue
        # 상세 주소가 프로필로 되돌아오면 그 화면의 항목은 이 칸의 것이 아님
        is_opened = f"/details/{name}" in result["url_path"]
        items = _entries(profile, _detail_section(result["dump"], name), name) if is_opened else []
        is_complete = result["is_complete"]
        if name == "featured" and section and len(section["items"]) > len(items):
            items, is_complete = section["items"], section.get("is_walked", False)
        if name == "featured":  # 광고 같은 다른 줄 제외: 카드는 첫 줄이 종류 이름
            items = [i for i in items if i.split("\n")[0].strip().lower() in CARD_KINDS] or items
        is_proven_empty = is_opened and not section
        profile["sections"][name] = "read" if items else "empty" if is_proven_empty else "not_read"
        if not items and not is_proven_empty:
            profile["not_read"].append(name)
        profile["details"][name] = {"text": result["dump"]["text"], "items": items, "is_complete": is_complete}
    profile["page_loads"] = loads
    profile["snapshot"] = snapshot_of(profile)
    # 사람이 읽는 화면 글은 데이터로 표시, 명령이 읽는 값(snapshot 등)은 그대로
    shown = view_commands.mark_untrusted(profile, ("profile_page", "details", "top_card_lines"))
    _private(folder / "profile.json", json.dumps(shown, ensure_ascii=False, indent=1).encode("utf-8"))
    # 요약에는 개수만: 내용은 파일에만 남음
    empty = [n for n, state in profile["sections"].items() if state == "empty"]
    summary = f"{loads} page loads, empty: {', '.join(empty) or 'none'}, not read: {', '.join(profile['not_read']) or 'none'}"
    if profile["not_split"]:
        summary += f"; one text each, read it in profile.json under details.<name>.text: {', '.join(profile['not_split'])}"
    left_out = list(dict.fromkeys(left_out))
    if left_out:
        summary += f"; left out of the pictures: {', '.join(left_out)}"
    return {"ok": not stopped, "left_out_of_pictures": left_out, "code": (stopped or {}).get("code", "ok"), "summary": summary, "path": str(folder / "profile.json"),
            "page_loads": loads, "seconds": round(time.time() - started, 1), "counts": {name: len(data["items"]) for name, data in profile["details"].items()},
            "has": {"headline": bool(profile["headline_guess"]), "about": bool(profile["about"]), "photo": profile["has_photo"],
                    "banner": profile["has_banner"]}}

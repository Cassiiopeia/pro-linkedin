"""글 재료 모으기: add(생각·장면·사실 저장) > 빈 곳 질문 1개 > check(초안 <-> 재료)
글은 에이전트가 쓰고, 여기서는 재료 보관과 대조만 함"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from linkedin_ops import backlog, brag, own_voice, store

STORE_NAME = "stories"
RULES_FILE = Path(__file__).with_name("story_rules.json")
# 본인이 한 말 (그 외 출처: file, git, chat, notes, web)
SOURCE_SAID = "said"
WORD_PATTERN = re.compile(r"[가-힣A-Za-z0-9]{2,}")
LINK_LINE_PATTERN = re.compile(r"https?://|^#")


def load_rules() -> dict:
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


def _stems(text: str) -> set[str]:
    """낱말 앞 두 글자 (조사·어미 차이 무시)"""
    return {word[:2].lower() for word in WORD_PATTERN.findall(text)}


def _shared_ratio(part: str, whole: str) -> float:
    """part 의 낱말 가운데 whole 에도 있는 비율 (0~1)"""
    stems = _stems(part)
    return len(stems & _stems(whole)) / len(stems) if stems else 0.0


def _is_told(item: dict, items: list[dict], text: str, min_ratio: float) -> bool:
    """이 재료에만 있는 낱말이 글에 있는지 (다른 재료와 겹치는 낱말은 근거가 안 됨)"""
    other_stems = _stems(" ".join(other["text"] for other in items if other is not item))
    own_stems = _stems(item["text"]) - other_stems or _stems(item["text"])
    return len(own_stems & _stems(text)) >= len(own_stems) * min_ratio


def _gaps(story: dict, rules: dict) -> list[str]:
    kept_parts = {item["part"] for item in story["items"]}
    asked_parts = set(story["no_answer"])
    return [part for part in rules["kinds"][story["kind"]] if part not in kept_parts and part not in asked_parts]


def _question(gaps: list[str], story: dict, rules: dict) -> str | None:
    """처음: 열린 초대 1번 > 그 뒤: 빈 곳 질문 1개 > 많이 말했으면 묻지 않음"""
    said_characters = sum(len(item["text"]) for item in story["items"] if item["source"] == SOURCE_SAID)
    if not gaps or said_characters >= rules["enough_said_characters"]:
        return None
    if not story.get("is_invited"):
        story["is_invited"] = True
        return rules["invitation"][story["language"]]
    return rules["questions"][gaps[0]][story["language"]]


def _answer(title: str, story: dict, rules: dict) -> dict:
    """저장된 재료 > 빈 곳, 먼저 찾아볼 곳, 질문 1개"""
    gaps = _gaps(story, rules)
    question = _question(gaps, story, rules)
    shown = {key: value for key, value in story.items() if key not in ("versions", "is_invited")}
    return {"title": title, **shown, "versions_kept": len(story.get("versions", [])), "missing": gaps, "look_first": rules["look_first"] if "scene" in gaps else [], "ask_user": question,
            "summary": f"{len(story['items'])} item(s) kept" + (f", missing: {', '.join(gaps)}" if gaps else ", ready to write"),
            "next": ("look in `look_first` yourself, `story add` what you find, then ask `ask_user` as it is, one message, and wait: no draft before their answer unless they say go on "
                     "(`ask_user` is null: they said enough, write with what is there); they do not know: `story add` with \"no_answer\": [part]") if gaps
            else "write the post from these items (references/writing.md, writing-posts.md), then `story check`"}


def add(data: dict) -> dict:
    """{title, kind?, language?, items:[{part, text, source}], no_answer?:[part]} > 저장 + 빈 곳"""
    rules, title = load_rules(), str(data.get("title", "")).strip()
    if not title:
        raise store.SettingError("story add needs a title")
    stories = backlog.load(STORE_NAME, {})
    story = stories.get(title) or {"kind": "retrospective", "language": "ko", "items": [], "no_answer": []}
    story["kind"] = data.get("kind", story["kind"])
    story["language"] = data.get("language", story["language"])
    if story["kind"] not in rules["kinds"] or story["language"] not in ("ko", "en"):
        raise store.SettingError(f"kind is one of {', '.join(rules['kinds'])}; language is ko or en")
    for item in data.get("items", []):
        part, text = item.get("part"), str(item.get("text", "")).strip()
        if part not in rules["parts"] or not text:
            raise store.SettingError(f"every item needs a text and a part: {', '.join(rules['parts'])}")
        if all(text != kept["text"] for kept in story["items"]):
            story["items"].append({"part": part, "text": text, "source": item.get("source", SOURCE_SAID)})
    no_answer = data.get("no_answer") or []
    if not isinstance(no_answer, list):
        raise store.SettingError('no_answer is a list of parts, for example ["thought"]')
    story["no_answer"] = sorted(set(story["no_answer"]) | set(no_answer))
    answer = _answer(title, story, rules)
    stories[title] = story
    backlog.save(STORE_NAME, stories)
    return answer


def _paragraphs(text: str) -> list[str]:
    """제목 줄, 링크, 해시태그를 뺀 문단"""
    blocks = [block.strip() for block in re.split(r"\n\s*\n", text.strip())]
    return [block for block in blocks[1:] if block and not LINK_LINE_PATTERN.search(block.splitlines()[0])]


def _sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+|\n+", text) if sentence.strip()]


def _changes(last_text: str, text: str) -> dict:
    """마지막으로 보여 준 글 <-> 새 글: 사라진 문장, 새 문장, 줄어든 비율"""
    old, new = _sentences(last_text), _sentences(text)
    return {"gone": [sentence for sentence in old if sentence not in new], "new": [sentence for sentence in new if sentence not in old],
            "shorter_percent": max(0, round(100 - 100 * len(text) / len(last_text)))}


def keep(data: dict) -> dict:
    """{title, text, is_accepted?} > 보여 준 글을 번호로 보관 (되돌리기용)"""
    title, text = str(data.get("title", "")).strip(), str(data.get("text", "")).strip()
    stories = backlog.load(STORE_NAME, {})
    if title not in stories or not text:
        return {"ok": False, "code": "story_not_found", "error": "story keep needs the title of a kept story and the text that was shown", "next": "story add first"}
    story = stories[title]
    versions = story.setdefault("versions", [])
    if not versions or versions[-1] != text:
        versions.append(text)
    # 마음에 든다고 한 글의 번호 (1부터), 그 뒤로는 말한 곳만 변경
    if data.get("is_accepted") is True:
        story["accepted_version"] = len(versions)
    backlog.save(STORE_NAME, stories)
    return {"title": title, "version": len(versions), "accepted_version": story.get("accepted_version"),
            "summary": f"version {len(versions)} kept" + (", accepted" if data.get("is_accepted") is True else ""),
            "next": "pictures and their order, then the approval message" if data.get("is_accepted") is True else "change only what they name, then `story check`"}


def check(title: str, text: str, story: dict) -> dict:
    """초안 <-> 재료: 빠진 말, 근거 없는 문단, 말하지 않은 감정, 활동 나열, 빼기로 한 것 + brag check 규칙"""
    rules = load_rules()
    kept_out = [item["text"] for item in story["items"] if item["part"] == "keep_out"]
    usable = [item for item in story["items"] if item["part"] not in ("keep_out", "picture")]
    material = "\n".join(item["text"] for item in usable)
    said = "\n".join(item["text"] for item in usable if item["source"] == SOURCE_SAID)
    facts = {"what": f"{title}\n{material}"}
    if any(item["part"] == "thanks" for item in usable):
        facts["thanks"] = title
    result = brag.check_text(text, facts, story["language"], said)
    # 글 길이: 자랑하기 글 한도 대신 LinkedIn 글 한도
    problems = [problem for problem in result["problems"] if problem["check"] != "length"]
    if len(text) > rules["max_characters"]:
        problems.append({"check": "length", "detail": f"{len(text)} characters; LinkedIn takes {rules['max_characters']}"})
    problems += [{"check": "kept_out", "detail": f"this had to stay out: {phrase}"} for phrase in kept_out if phrase.lower() in text.lower()]
    problems += [{"check": "feeling_not_said", "detail": f"'{found}': the person did not say this; tell what happened or what they did after it"}
                 for found in sorted(set(re.findall(rules["feeling_pattern"], text))) if found not in said]
    # 아래는 참고: 에이전트가 읽고 판단
    unused = [item["text"] for item in usable if item["part"] in rules["parts_to_use"]
              and not _is_told(item, usable, text, rules["min_shared_ratio_item"])]
    loose = [block for block in _paragraphs(text) if _shared_ratio(block, f"{title}\n{material}") < rules["min_shared_ratio_paragraph"]]
    activities = re.findall(rules["activity_pattern"], text)
    notes = list(result["notes"]) + own_voice.notes(text, said)
    if len(activities) > rules["max_activity_sentences"]:
        notes.append(f"activity_list: {len(activities)} sentences only report a thing done ({', '.join(activities[:4])}); keep the ones that led to something")
    if usable and not any(item["part"] == "scene" for item in usable):
        notes.append("no_scene: nothing concrete happened in this text yet; look for one or ask for one")
    versions = story.get("versions", [])
    return {"ok": not problems, "code": "ok" if not problems else "story_text_needs_changes", "problems": problems,
            "since_last_shown": _changes(versions[-1], text) if versions else None,
            "not_in_text": unused, "paragraphs_without_source": loose, "notes": notes,
            "summary": f"{len(problems)} problem(s), {len(unused)} thing(s) they said may be missing, {len(loose)} paragraph(s) without a source",
            "next": ("every sentence in `since_last_shown` must answer something they asked for: put back the rest, word for word; " if versions else "") + "read `not_in_text` and `paragraphs_without_source`: put in what matters, remove what came from nowhere; fix `problems`; show the post, then `story keep`"}


def command(args) -> dict:
    """story add|show|check|keep: 재료 저장, 다시 보기, 초안 대조, 보여 준 글 보관"""
    if args.action == "show":
        stories = backlog.load(STORE_NAME, {})
        if args.title in stories and args.version:
            versions = stories[args.title].get("versions", [])
            if not 1 <= args.version <= len(versions):
                raise store.SettingError(f"{len(versions)} version(s) are kept")
            return {"title": args.title, "version": args.version, "text": versions[args.version - 1], "next": "show it; they want it: `story keep` it again"}
        if args.title in stories:
            return _answer(args.title, stories[args.title], load_rules())
        return {"stories": list(stories), "summary": f"{len(stories)} kept", "next": "story show --title TITLE, or story add"}
    raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except ValueError as error:
        return {"ok": False, "code": "bad_input", "error": f"input is not valid JSON: {error}", "next": "write the JSON to a file and run again with --input FILE"}
    if args.action in ("add", "keep"):
        return add(data) if args.action == "add" else keep(data)
    title = str(data.get("title", "")).strip()
    story = backlog.load(STORE_NAME, {}).get(title)
    if not story:
        return {"ok": False, "code": "story_not_found", "error": f"no material is kept under '{title}'", "next": "story add first, with the same title"}
    return check(title, str(data.get("text", "")), story)

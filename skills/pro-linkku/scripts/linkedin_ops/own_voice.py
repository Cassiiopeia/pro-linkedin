"""본인 말투: 본인 글 전문 읽기 > 습관 계산(어미, 표시, 길이, 처음과 끝) > 저장 > 초안과 대조
글 전문과 습관은 이 컴퓨터에만 저장"""
from __future__ import annotations

import collections
import html
import re
import statistics
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

from linkedin_ops.input_text import read_input
from linkedin_ops import backlog, natural, store

STORE_NAME = "own_voice"
# 로그인 없이 열리는 공개 글 화면 (글 번호 > 전문)
PUBLIC_POST_URL = "https://www.linkedin.com/embed/feed/update/urn:li:activity:{activity}"
POST_TEXT_PATTERN = re.compile(r'<p[^>]*commentary"[^>]*>(.*?)</p>', re.S)
FETCH_TIMEOUT_SECONDS = 15
TEXT_SEPARATOR = "====="
# 그림이나 링크뿐인 글은 말투가 아님
MIN_KOREAN_CHARACTERS = 80
ENDINGS = {"~습니다": r"니다$", "~해요": r"[요죠]$", "~다": r"(?<!니)다$"}
MARKS = {"!": r"!", ":)": r":\)|:D", "ㅎㅎ, ㅋㅋ": r"ㅎㅎ|ㅋㅋ", "..": r"\.\.|…", "~": r"~(?!\d)", "emoji": "[\U0001F300-\U0001FAFF]",
         "brackets": r"\([^)\n]*[가-힣][^)\n]*\)"}


def full_text(activity: str) -> str | None:
    """공개 글 번호 > 줄바꿈을 살린 전문 (공개가 아니면 None)"""
    request = urllib.request.Request(PUBLIC_POST_URL.format(activity=activity), headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as answer:
            page = answer.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError):
        return None
    found = POST_TEXT_PATTERN.search(page)
    if not found:
        return None
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>", "\n", found.group(1)))).strip()


def _prose(text: str) -> str:
    return natural.LINK_OR_HASHTAG.sub("", text).strip()


def habits(texts: list[str]) -> dict:
    """본인 글 여러 개 > 습관 (표시는 쓴 글의 비율 0~1)"""
    prose = [_prose(text) for text in texts]
    sentences = [s.strip() for text in prose for s in natural.SENTENCE.findall(text) if len(re.findall("[가-힣]", s)) > 3]
    bare = [re.sub(r"[^가-힣]+$", "", sentence) for sentence in sentences]
    endings = collections.Counter(name for sentence in bare for name, regex in ENDINGS.items() if re.search(regex, sentence))
    paragraphs = [len(natural.SENTENCE.findall(block)) for text in prose for block in re.split(r"\n\s*\n", text) if block.strip()]
    lines = [[line.strip() for line in text.splitlines() if line.strip() and not line.strip().endswith(":")] for text in prose]
    return {"base_ending": endings.most_common(1)[0][0] if endings else "", "endings": dict(endings.most_common()),
            "marks": {name: round(sum(bool(re.search(regex, text)) for text in prose) / len(prose), 2) for name, regex in MARKS.items()},
            "characters": round(statistics.median(len(text) for text in texts)),
            "sentence_characters": round(statistics.median(len(sentence) for sentence in sentences)) if sentences else 0,
            "longest_sentence": max((len(sentence) for sentence in sentences), default=0),
            "sentences_per_paragraph": round(statistics.mean(paragraphs), 1) if paragraphs else 0,
            "hashtags": round(statistics.median(len(natural.HASHTAG.findall(text)) for text in texts)),
            "opens_with": [text_lines[0][:120] for text_lines in lines if text_lines][:3],
            "closes_with": [text_lines[-1][:120] for text_lines in lines if text_lines][:3]}


def kept() -> dict:
    """배운 말투 (없으면 빈 값: 제외한 글 번호만 있는 경우 포함)"""
    voice = backlog.load(STORE_NAME, {})
    return voice if voice.get("habits") else {}


def _skipped() -> list[str]:
    return backlog.load(STORE_NAME, {}).get("skipped", [])


def _drop(skipped: list[str]) -> None:
    """본인 글이 아닌 것을 배운 말투에서 제거 > 남은 글로 다시 계산 (남은 글 없음: 제외 번호만 저장)"""
    voice = kept()
    left = [post for post in voice.get("posts", []) if post["activity"] not in skipped]
    if left:
        _keep(left, skipped)
    else:
        backlog.save(STORE_NAME, {"skipped": skipped})


def _keep(posts: list[dict], skipped: list[str]) -> dict:
    learned = habits([post["text"] for post in posts])
    backlog.save(STORE_NAME, {"habits": learned, "posts": posts, "skipped": skipped})
    return learned


def learn(limit: int = 5, skip: str = "", input_path: str = "") -> dict:
    """본인 글 최근 N개(또는 파일) > 전문 > 습관 저장; skip: 본인이 쓰지 않은 글 번호 (다음에도 제외)"""
    skipped = sorted(set(_skipped()) | {part.strip() for part in skip.split(",") if part.strip()})
    hidden = []
    # 읽기 전에 먼저 제외 (읽기 실패, 남은 글 없음에도 적용)
    if skip:
        _drop(skipped)
    if input_path:
        blocks = read_input(input_path).split(TEXT_SEPARATOR)
        posts = [{"activity": "", "text": block.strip()} for block in blocks if block.strip()]
    else:
        from linkedin_ops import commands  # 순환 import 방지
        answer = commands.read_command(SimpleNamespace(what="posts", url=None, limit=max(1, min(limit + len(skipped), 100))))
        if not answer.get("ok"):
            return answer
        rows = [row for row in answer["posts"] if row["activity"] not in skipped][:limit]
        found = [{"activity": row["activity"], "text": full_text(row["activity"])} for row in rows]
        posts, hidden = [post for post in found if post["text"]], [post["activity"] for post in found if not post["text"]]
    posts = [post for post in posts if len(re.findall("[가-힣]", post["text"])) >= MIN_KOREAN_CHARACTERS]
    if not posts:
        return {"ok": False, "code": "no_own_text", "error": "no post of their own could be read in full", "not_public": hidden,
                "skipped": skipped,
                "next": "`view post --url NUMBER` for a post only connections see, or ask for one text they typed without AI (chat messages they agree to share do); save the texts to a file "
                        f"({TEXT_SEPARATOR} between two) and run `voice learn --input FILE`"}
    return {"habits": _keep(posts, skipped), "learned_from": [{"activity": post["activity"], "starts": post["text"][:60]} for post in posts],
            "not_public": hidden, "skipped": skipped, "summary": f"voice learned from {len(posts)} post(s)",
            "next": "ask once whether they wrote these themselves; not theirs: `voice learn --skip NUMBER`. Read the posts (`voice show`) before writing"}


def notes(text: str, said: str = "") -> list[str]:
    """초안 <-> 본인 습관: 저장된 말투 없음, 본인이 안 쓰는 표시"""
    voice, prose = kept(), _prose(text)
    marks = voice["habits"]["marks"] if voice else {}
    foreign = [name for name, regex in MARKS.items() if not marks.get(name) and re.search(regex, prose) and not re.search(regex, said)]
    found = [] if voice else ["no_voice_kept: this draft does not know how the person writes; run `voice learn` first"]
    if foreign:
        found.append(f"mark_not_theirs: {', '.join(foreign)} is in none of their posts or words; take it out")
    return found


def forget() -> dict:
    backlog.save(STORE_NAME, {"skipped": _skipped()})
    return {"summary": "the learned voice is removed; skipped post numbers stay"}


def shown() -> dict:
    """voice show 에 붙는 부분: 습관 + 본인 글 전문"""
    voice = kept()
    if not voice:
        return {"learned": None, "next": "voice learn"}
    return {"learned": voice["habits"], "own_posts": [post["text"] for post in voice["posts"]]}


def command(args) -> dict:
    if args.action == "learn":
        return learn(args.limit, args.skip or "", args.input or "")
    if args.action == "forget":
        return forget()
    raise store.SettingError("voice takes show, set, unset, learn or forget")

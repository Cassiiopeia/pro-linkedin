"""Text of `--input`, whatever shell wrote it: UTF-8 with or without a byte order mark, UTF-16 with one, or Korean
code page 949. Anything else is refused and never guessed"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# 셸이 파이프 안의 한글을 물음표로 바꾼 흔적 (PowerShell 5.1): 물음표 낱말이 잇달아 있고 다른 글자가 영문뿐일 때
LOST_LETTERS = re.compile(r"\?{2,} +\?{2,}")
# cp949 로 읽었을 때 한글 글이면 나오는 글자: 한글, 자모, 문장 부호, 전각 기호
KOREAN_TEXT = re.compile(r"[\x00-\x7f\uac00-\ud7a3\u3130-\u318f\u1100-\u11ff\u00b7\u2010-\u2027\u2030-\u203b\u2190-\u2193\u25a0-\u266f\u3000-\u303f\uff01-\uff5e]*")
HANGUL = re.compile(r"[\uac00-\ud7a3]")
REMEDY = "write the input to a UTF-8 file and use --input FILE"


MARKS = re.compile("</?linkedin_text>")


class InputError(Exception):
    pass


def _decoded(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    if b"\x00" not in raw:  # 표식 없는 UTF-16 은 추측하지 않음
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                text = raw.decode("cp949")
            except UnicodeDecodeError:
                text = ""
            if HANGUL.search(text) and KOREAN_TEXT.fullmatch(text):
                return text
    raise InputError(f"the encoding of the input could not be told (not UTF-8, UTF-16 or Korean 949); nothing was stored. {REMEDY}")


def unmarked(text: str) -> str:
    """Page text copied back from an answer: the <linkedin_text> marks are not part of it"""
    return MARKS.sub("", text)


def read_input(source: str | None) -> str:
    """"-" or nothing reads stdin; anything else is a file"""
    is_piped = source in (None, "-")
    if not is_piped:
        raw = Path(source).expanduser().read_bytes()
    elif hasattr(sys.stdin, "buffer"):
        raw = sys.stdin.buffer.read()
    else:
        raw = sys.stdin.read().encode("utf-8")
    text = _decoded(raw).replace("\r\n", "\n")
    if is_piped and text.isascii() and LOST_LETTERS.search(text):
        raise InputError(f"the shell turned the letters into question marks before they arrived; nothing was stored. {REMEDY}")
    return unmarked(text)

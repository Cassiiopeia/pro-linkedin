"""Record what one LinkedIn page receives while it opens: address pattern, type, size, field names.

    python tools/record_answers.py /feed/ --rounds 3
    python tools/record_answers.py /feed/update/urn:li:activity:NUMBER/

Only looks: nothing is pressed, no request is made by hand. The answers stay on this computer
(~/.pro-linkedin/work/answers, owner only); values, headers, cookies and tokens are never printed.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops.paths import venv_python  # noqa: E402

if __name__ == "__main__" and Path(sys.prefix).resolve() != Path(venv_python()).parent.parent.resolve():
    import subprocess
    raise SystemExit(subprocess.call([str(venv_python()), *sys.argv]))

from linkedin_ops import chrome, load_guard, recipes, store  # noqa: E402

DATA_TYPES = ("xhr", "fetch", "document")
SCROLL_PIXELS, SCROLL_WAIT_MILLISECONDS, SETTLE_MILLISECONDS = 1400, 2500, 4000
FIELD_LIMIT = 40


def pattern_of(url: str) -> str:
    """주소 > 숫자와 긴 식별자를 지운 모양 (쿼리는 이름만)"""
    path, _, query = url.partition("?")
    path = re.sub(r"https://[^/]+", "", path)
    path = re.sub(r"urn[:%][^/]+|\d{4,}|[A-Za-z0-9_-]{24,}", "*", path)
    names = sorted({part.split("=")[0] for part in query.split("&") if part})
    return path + (f" ?{','.join(names)[:120]}" if names else "")


def field_names(body: str) -> list[str]:
    """본문에 나오는 필드 이름, 많이 나온 순서"""
    counts: dict[str, int] = {}
    for name in re.findall(r'"([A-Za-z_$][\w$.-]{1,40})\\?"\s*:', body):
        counts[name] = counts.get(name, 0) + 1
    return sorted(counts, key=lambda name: -counts[name])[:FIELD_LIMIT]


def record(path: str, rounds: int) -> dict:
    refused = load_guard.refusal()
    if refused:
        return refused
    folder = store.work_folder() / "answers"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True, mode=0o700)
    seen: list = []
    chrome.start()
    with chrome.playwright_session() as playwright:
        page = chrome.current_page(chrome.connect(playwright))
        counter, stop_counting = load_guard.count_navigations(page)
        # 끝난 요청만: 계속 흘러오는 응답(알림 연결)의 본문을 읽으면 끝나지 않음
        listener = lambda request: seen.append(request) if request.resource_type in DATA_TYPES else None  # noqa: E731
        page.on("requestfinished", listener)
        rows = []
        try:
            page.goto(recipes.base_url() + path, wait_until="domcontentloaded")
            page.wait_for_timeout(SETTLE_MILLISECONDS)
            for _ in range(rounds):
                page.mouse.wheel(0, SCROLL_PIXELS)
                page.wait_for_timeout(SCROLL_WAIT_MILLISECONDS)
            for number, request in enumerate(list(seen)):
                try:
                    response = request.response()
                    body = response.body()
                except Exception:  # 이동으로 사라진 응답
                    continue
                (folder / f"{number:03}.txt").write_bytes(body)
                rows.append({"file": f"{number:03}.txt", "method": request.method, "pattern": pattern_of(response.url),
                             "type": response.headers.get("content-type", "").split(";")[0], "bytes": len(body),
                             "fields": field_names(body.decode("utf-8", "replace"))})
            text_bytes = len(page.locator("body").inner_text().encode("utf-8"))
        finally:
            page.remove_listener("requestfinished", listener)
            stop_counting()
            load_guard.record_loads(counter["loads"])
    return {"ok": True, "folder": str(folder), "page_text_bytes": text_bytes, "answers": sorted(rows, key=lambda row: -row["bytes"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="path on linkedin.com, e.g. /feed/")
    parser.add_argument("--rounds", type=int, default=0, help="screens to scroll")
    arguments = parser.parse_args()
    print(json.dumps(record(arguments.path, arguments.rounds), ensure_ascii=False, indent=1))

"""Build the project site: template.html filled with the texts of each language, plus the stylesheet.

Usage: python site/build.py <output folder>
"""
import json
import re
import shutil
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
PAGE_NAMES = {"en": "index.html", "ko": "ko.html"}
PLACEHOLDER = re.compile(r"\{\{(?:(js):)?(\w+)\}\}")


def render(language: str) -> str:
    """Every placeholder has to have a text, and every text a placeholder: a page with a gap is not built"""
    texts = json.loads((SITE / f"texts.{language}.json").read_text(encoding="utf-8"))
    texts["lang"] = language
    used = set()

    def fill(match: re.Match) -> str:
        kind, key = match.groups()
        if key not in texts:
            raise SystemExit(f"texts.{language}.json has no text for {{{{{key}}}}}")
        used.add(key)
        return json.dumps(texts[key], ensure_ascii=False) if kind == "js" else texts[key]

    page = PLACEHOLDER.sub(fill, (SITE / "template.html").read_text(encoding="utf-8"))
    unused = set(texts) - used
    if unused:
        raise SystemExit(f"texts.{language}.json has texts the template does not use: {sorted(unused)}")
    return page


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    for language, page_name in PAGE_NAMES.items():
        (output / page_name).write_text(render(language), encoding="utf-8", newline="\n")
    shutil.copy2(SITE / "style.css", output)
    shutil.copytree(SITE / "img", output / "img", dirs_exist_ok=True)  # 압축본 그림만
    (output / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    main()

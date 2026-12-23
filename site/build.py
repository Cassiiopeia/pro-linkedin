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
SITE_URL = "https://cassiiopeia.github.io/pro-linkedin/"
# 검색엔진에 알리는 주소: 영어는 폴더 주소, 한국어는 ko.html (template.html 의 hreflang 과 같은 값)
PAGE_URLS = {"en": SITE_URL, "ko": f"{SITE_URL}ko.html"}
# 에이전트별 설치 명령: README.md 의 Install 표와 같은 명령
SKILLS_ADD = "npx skills add Cassiiopeia/pro-linkedin -g -a"
AGENT_INSTALLS = (
    ("Claude Code", "claude plugin marketplace add Cassiiopeia/pro-linkedin\n"
                    "claude plugin install pro-linkedin@pro-linkedin-marketplace --scope user"),
    ("Codex", "codex plugin marketplace add Cassiiopeia/pro-linkedin\ncodex plugin add pro-linkedin@pro-linkedin-marketplace"),
    ("Antigravity", f"{SKILLS_ADD} antigravity"),
    ("Gemini CLI", "gemini extensions install https://github.com/Cassiiopeia/pro-linkedin"),
    ("Cursor", f"{SKILLS_ADD} cursor"),
    ("GitHub Copilot", f"{SKILLS_ADD} github-copilot"),
    ("omp", "omp plugin marketplace add Cassiiopeia/pro-linkedin\nomp plugin install pro-linkedin@pro-linkedin-marketplace"),
    ("pi", "pi install git:github.com/Cassiiopeia/pro-linkedin"),
    ("Qwen Code", "qwen extensions install Cassiiopeia/pro-linkedin:pro-linkedin"),
)
PLACEHOLDER = re.compile(r"\{\{(?:(js):)?(\w+)\}\}")


def agent_installs(texts: dict) -> str:
    """에이전트 선택 탭과 명령 상자 (스크립트가 꺼지면 이름과 함께 모두 보임)"""
    picks, boxes = [], []
    for index, (name, command) in enumerate(AGENT_INSTALLS):
        checked = " checked" if index == 0 else ""
        picks.append(f'<label><input type="radio" name="agent" value="agent-{index}"{checked}><span>{name}</span></label>')
        boxes.append(f'<div class="command" id="agent-{index}"><code aria-label="{name}">{command}</code>'
                     f'<button type="button" hidden data-copy="{command}" aria-label="{name}: {texts["copy_install"]}">{texts["copy"]}</button></div>')
    return f'<div class="picks" role="radiogroup" aria-label="{texts["agent"]}">{"".join(picks)}</div>{"".join(boxes)}'


def render(language: str) -> str:
    """Every placeholder has to have a text, and every text a placeholder: a page with a gap is not built"""
    texts = json.loads((SITE / f"texts.{language}.json").read_text(encoding="utf-8"))
    texts["lang"] = language
    texts["agent_installs"] = agent_installs(texts)
    used = {"agent", "copy_install"}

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


def sitemap() -> str:
    """Both language pages, each naming the other, so a search engine can find them without a link."""
    alternates = "".join(
        f'<xhtml:link rel="alternate" hreflang="{language}" href="{url}"/>' for language, url in PAGE_URLS.items()
    )
    urls = "".join(f"<url><loc>{url}</loc>{alternates}</url>\n" for url in PAGE_URLS.values())
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        f"{urls}</urlset>\n"
    )


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    for language, page_name in PAGE_NAMES.items():
        (output / page_name).write_text(render(language), encoding="utf-8", newline="\n")
    shutil.copy2(SITE / "style.css", output)
    shutil.copytree(SITE / "img", output / "img", dirs_exist_ok=True)  # 압축본 그림만
    (output / "sitemap.xml").write_text(sitemap(), encoding="utf-8", newline="\n")
    (output / ".nojekyll").write_text("", encoding="utf-8")


if __name__ == "__main__":
    main()

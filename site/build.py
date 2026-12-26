"""Build the project site: template.html filled with the texts of each language, plus the stylesheet.

Usage: python site/build.py <output folder>
       python site/build.py --check | --write-readme
"""
import json
import re
import shutil
import sys
from pathlib import Path

from feature_sections import check_catalog, features_html, load_catalog, readme_drift, settings_html

SITE = Path(__file__).resolve().parent
PAGE_NAMES = {"en": "index.html", "ko": "ko.html"}
SITE_URL = "https://cassiiopeia.github.io/pro-linkku/"
# 검색엔진에 알리는 주소: 영어는 폴더 주소, 한국어는 ko.html
PAGE_URLS = {"en": SITE_URL, "ko": f"{SITE_URL}ko.html"}
# 에이전트별 설치 명령: README.md 의 Install 표와 같은 명령
SKILLS_ADD = "npx skills add Cassiiopeia/pro-linkku -g -a"
AGENT_INSTALLS = (
    ("Claude Code", "claude plugin marketplace add Cassiiopeia/pro-linkku\n"
                    "claude plugin install pro-linkku@pro-linkku-marketplace --scope user"),
    ("Codex", "codex plugin marketplace add Cassiiopeia/pro-linkku\ncodex plugin add pro-linkku@pro-linkku-marketplace"),
    ("Antigravity", f"{SKILLS_ADD} antigravity"),
    ("Gemini CLI", "gemini extensions install https://github.com/Cassiiopeia/pro-linkku"),
    ("Cursor", f"{SKILLS_ADD} cursor"),
    ("GitHub Copilot", f"{SKILLS_ADD} github-copilot"),
    ("omp", "omp plugin marketplace add Cassiiopeia/pro-linkku\nomp plugin install pro-linkku@pro-linkku-marketplace"),
    ("pi", "pi install git:github.com/Cassiiopeia/pro-linkku"),
    ("Qwen Code", "qwen extensions install Cassiiopeia/pro-linkku:pro-linkku"),
)
LOCALES = {"en": "en_US", "ko": "ko_KR"}
REPOSITORY_URL = "https://github.com/Cassiiopeia/pro-linkku"
PLACEHOLDER = re.compile(r"\{\{(?:(js|block):)?(\w+)\}\}")


def agent_installs(texts: dict) -> str:
    """에이전트 선택 탭과 명령 상자 (스크립트가 꺼지면 이름과 함께 모두 보임)"""
    picks, boxes = [], []
    for index, (name, command) in enumerate(AGENT_INSTALLS):
        checked = " checked" if index == 0 else ""
        picks.append(f'<label><input type="radio" name="agent" value="agent-{index}"{checked}><span>{name}</span></label>')
        boxes.append(f'<div class="command" id="agent-{index}"><code aria-label="{name}">{command}</code>'
                     f'<button type="button" hidden data-copy="{command}" aria-label="{name}: {texts["copy_install"]}">{texts["copy"]}</button></div>')
    return f'<div class="picks" role="radiogroup" aria-label="{texts["agent"]}">{"".join(picks)}</div>{"".join(boxes)}'


def language_links(tag: str = "link") -> str:
    """각 언어 주소와, 다른 언어 사용자에게 보일 기본 주소(영어)"""
    urls = {**PAGE_URLS, "x-default": PAGE_URLS["en"]}
    end = "/>" if ":" in tag else ">"
    return "".join(f'<{tag} rel="alternate" hreflang="{language}" href="{url}"{end}' for language, url in urls.items())


def structured_data(language: str, texts: dict) -> str:
    """검색엔진용 프로그램 정보 (schema.org)"""
    data = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": texts["brand"], "alternateName": ["pro-linkku"] + (["Linkku"] if language == "ko" else []),
            "description": texts["description"], "url": PAGE_URLS[language], "image": texts["share_image"], "inLanguage": language,
            "applicationCategory": "BusinessApplication", "operatingSystem": "macOS, Windows, Linux", "sameAs": REPOSITORY_URL,
            "author": {"@type": "Person", "name": "Cassiiopeia", "url": "https://github.com/Cassiiopeia"},
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def render(language: str) -> str:
    """Every placeholder has to have a text, and every text a placeholder: a page with a gap is not built"""
    texts = json.loads((SITE / f"texts.{language}.json").read_text(encoding="utf-8"))
    texts["lang"] = language
    texts["agent_installs"] = agent_installs(texts)
    texts.update(page_url=PAGE_URLS[language], locale=LOCALES[language], language_links=language_links(),
                 share_image=f"{SITE_URL}img/linkku-before-after.{language}.jpg")
    texts["structured_data"] = structured_data(language, texts)
    used = {"agent", "copy_install"}

    blocks = {"features": features_html(language), "settings": settings_html(language)}

    def fill(match: re.Match) -> str:
        kind, key = match.groups()
        if kind == "block":
            return blocks[key]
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
    alternates = language_links("xhtml:link")
    urls = "".join(f"<url><loc>{url}</loc>{alternates}</url>\n" for url in PAGE_URLS.values())
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        f"{urls}</urlset>\n"
    )


def check(is_writing_readme: bool) -> None:
    """기능 목록 <-> 코드, README 표, 두 언어 페이지"""
    problems = check_catalog(load_catalog())
    drifted = readme_drift(is_writing_readme)
    if drifted and not is_writing_readme:
        problems.append(f"out of date, run `python site/build.py --write-readme`: {', '.join(drifted)}")
    if problems:
        raise SystemExit("\n".join(problems))
    for language in PAGE_NAMES:
        render(language)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if sys.argv[1] in ("--check", "--write-readme"):
        check(sys.argv[1] == "--write-readme")
        return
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

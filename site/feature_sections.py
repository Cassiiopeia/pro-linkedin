"""전체 기능·설정 구역과 README 표: 기능은 features.json, 설정은 파이썬 표에서 생성

features.json (기능) 과 설정 표 (limits.py, settings_table.py) > 사이트 구역, README 표. 명령·화면·설정이 빠지면 검사 실패
"""
import argparse
import json
import re
import sys
from html import escape
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
SCRIPTS = ROOT / "skills" / "pro-linkku" / "scripts"
REPOSITORY_URL = "https://github.com/Cassiiopeia/pro-linkku"
READMES = {"en": ROOT / "README.md", "ko": ROOT / "README.ko.md"}
SYSTEMS = (("macos", "Mac"), ("windows", "Windows"))
JUMP_LABEL = {"en": "Feature groups", "ko": "기능 묶음"}
FEATURE_HEADERS = {"en": "| Feature | Say this | macOS | Windows |", "ko": "| 기능 | 이렇게 말하면 | macOS | Windows |"}
SETTING_HEADERS = {"en": "| Setting | Say this |", "ko": "| 설정 | 이렇게 말하면 |"}
# 표시가 빈 칸의 뜻을 표 위에 밝힘
LEGEND = {"en": "✅ links to the record of a real-account run on that system. An empty cell has no such record yet.",
          "ko": "✅ 는 그 운영체제에서 실제 계정으로 실행한 기록으로 이어져요. 빈 칸은 아직 기록이 없어요."}


def load_catalog() -> dict:
    return json.loads((SITE / "features.json").read_text(encoding="utf-8"))


def setting_entries() -> list[dict]:
    """설정 문구를 읽는 한 곳: limits.py 와 settings_table.py 의 행 (words 순서)

    제목이 비어 있으면 한도 표의 이름을 그대로 씀
    """
    sys.path.insert(0, str(SCRIPTS))
    from linkedin_ops import limits, settings_table

    rows = [(f"voice.{name}", setting.words, "", "") for name, setting in settings_table.VOICE.items()]
    rows += [(name, limit.words, limit.label_ko, limit.description[:1].upper() + limit.description[1:])
             for name, limit in limits.TABLE.items()]
    rows += [(name, setting.words, "", "") for name, setting in settings_table.TABLE.items() if setting.words]
    return [{"key": key, "is_on_site": words.is_on_site,
             "ko": {"title": words.ko_title or ko_label, "say": words.ko_say},
             "en": {"title": words.en_title or en_label, "say": words.en_say}}
            for key, words, ko_label, en_label in sorted(rows, key=lambda row: row[1].order)]


def code_ids() -> set[str]:
    """코드가 제공하는 것 (명령, 화면, 읽기, 게시 동작, 프로필 칸, 설정)"""
    sys.path.insert(0, str(SCRIPTS))
    sys.dont_write_bytecode = True
    import linkedin_cli
    from linkedin_ops import store, view_commands

    parser = linkedin_cli.build_parser()
    commands = next(action for action in parser._actions if isinstance(action, argparse._SubParsersAction)).choices
    reads = next(action for action in commands["read"]._actions if action.dest == "what").choices
    recipes = json.loads((SCRIPTS / "linkedin_ops" / "recipes.json").read_text(encoding="utf-8"))
    sections = json.loads((SCRIPTS / "linkedin_ops" / "form_sections.json").read_text(encoding="utf-8"))
    return {*(f"command:{name}" for name in commands), *(f"view:{name}" for name in view_commands.TARGETS),
            *(f"read:{name}" for name in reads), *(f"action:{name}" for name in recipes["actions"]),
            *(f"form:{name}" for name in sections["sections"]), *(f"config:{name}" for name in store.settings())}


def check_catalog(catalog: dict) -> list[str]:
    """빠진 항목, 없어진 항목, 잘못된 묶음"""
    listed = [name for feature in catalog["features"] for name in feature["covers"]]
    available = code_ids()  # (스크립트 경로를 먼저 잡음)
    # 설정은 표의 행이 곧 목록 (words 가 없는 행은 일부러 뺀 것)
    from linkedin_ops import limits, settings_table

    listed += [f"config:{name}" for name in (*limits.TABLE, *settings_table.TABLE)] + catalog["internal"]
    problems = [f"site/features.json does not list {name}" for name in sorted(available - set(listed))]
    problems += [f"site/features.json lists what the code does not have: {name}" for name in sorted(set(listed) - available)]
    problems += [f"site/features.json: {feature['key']} names an unknown group" for feature in catalog["features"]
                 if feature["group"] not in catalog["groups"]]
    return problems


def _chips(evidence: dict) -> str:
    return "".join(f'<span class="os">{name}</span>' for system, name in SYSTEMS if evidence[system])


def features_html(language: str) -> str:
    catalog = load_catalog()
    groups = []
    for key, names in catalog["groups"].items():
        rows = "".join(
            f'<li><div><b>{escape(feature[language]["title"])}</b><span>{escape(feature[language]["line"])}</span></div>'
            f'<div><q class="say">{escape(feature[language]["say"])}</q></div><p class="chips">{_chips(feature["evidence"])}</p></li>'
            for feature in catalog["features"] if feature["group"] == key)
        groups.append((key, names[language], rows))
    jumps = "".join(f'<a href="#all-{key}">{title}</a>' for key, title, _ in groups)
    return f'<nav class="jumps" aria-label="{JUMP_LABEL[language]}">{jumps}</nav>' + "".join(
        f'<div class="group" id="all-{key}"><h3>{title}</h3><ul>{rows}</ul></div>' for key, title, rows in groups)


def settings_html(language: str) -> str:
    items = "".join(f'<li><b>{escape(setting[language]["title"])}</b><q class="say">{escape(setting[language]["say"])}</q></li>'
                    for setting in setting_entries() if setting["is_on_site"])
    return f'<ul class="settings">{items}</ul>'


def features_markdown(language: str) -> str:
    rows = [LEGEND[language], "", FEATURE_HEADERS[language], "|---|---|---|---|"]
    for feature in load_catalog()["features"]:
        marks = " | ".join(f"[✅]({REPOSITORY_URL}/issues/{feature['evidence'][system]})" if feature["evidence"][system] else ""
                           for system, _ in SYSTEMS)
        rows.append(f"| {feature[language]['title']} | {feature[language]['say']} | {marks} |")
    return "\n".join(rows)


def settings_markdown(language: str) -> str:
    rows = [SETTING_HEADERS[language], "|---|---|"]
    rows += [f"| {setting[language]['title']} | {setting[language]['say']} |" for setting in setting_entries()]
    return "\n".join(rows)


def _with_block(text: str, name: str, body: str) -> str:
    pattern = re.compile(rf"(<!-- {name}:start -->\n).*?(\n<!-- {name}:end -->)", re.DOTALL)
    if not pattern.search(text):
        raise SystemExit(f"a README has no {name} markers")
    return pattern.sub(lambda match: match.group(1) + body + match.group(2), text)


def readme_drift(is_writing: bool) -> list[str]:
    """표가 다른 README 목록 (is_writing: 새로 씀)"""
    drifted = []
    for language, path in READMES.items():
        text = path.read_text(encoding="utf-8")
        updated = _with_block(_with_block(text, "features", features_markdown(language)), "settings", settings_markdown(language))
        if updated != text:
            drifted.append(path.name)
            if is_writing:
                path.write_text(updated, encoding="utf-8", newline="\n")
    return drifted

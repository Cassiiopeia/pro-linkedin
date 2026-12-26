"""Every shipped Korean text reads as written by a person (natural_rules.json), and the rule itself catches what it must"""
import ast
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "pro-linkku"
OPS = SKILL / "scripts" / "linkedin_ops"
sys.path.insert(0, str(SKILL / "scripts"))
from linkedin_ops import natural, profile_text  # noqa: E402

KOREAN = re.compile("[가-힣]")
# 규칙 자체를 적은 파일은 금지어를 담고 있어 제외
# recipes.json 은 LinkedIn 화면에 있는 버튼 이름
RULE_FILES = {"natural_rules.json", "ad_rules.json", "projects_rules.json", "recipes.json"}
TALK_PAGES = ("SKILL.md", "references/one-post.md", "references/conversation.md", "references/post-kinds.md", "references/posts.md", "references/profile.md", "references/nudge.md")
EXAMPLE_PAGES = ("references/post-examples.md", "references/profile-text-examples.md")


def json_strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from json_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from json_strings(item)
    elif isinstance(value, str):
        yield value


def python_strings(path: Path):
    """한국어 문장 상수만 (docstring 제외)"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = {id(node.body[0].value) for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body and isinstance(node.body[0], ast.Expr)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            yield node.value


def shipped_texts():
    """(where, text) of every Korean sentence a person can see"""
    for name in EXAMPLE_PAGES:
        for block in re.findall(r"```text\n(.*?)\n```", (SKILL / name).read_text(encoding="utf-8"), re.S):
            yield name, block
    for name in TALK_PAGES:
        for quoted in re.findall(r'"([^"\n]*)"', (SKILL / name).read_text(encoding="utf-8")):
            yield name, quoted
    for path in sorted(OPS.glob("*.json")):
        if path.name not in RULE_FILES:
            yield from ((path.name, text) for text in json_strings(json.loads(path.read_text(encoding="utf-8"))))
    for path in sorted(OPS.glob("*.py")):
        if not path.name.startswith("page_") and path.name != "screen_words.py":  # 화면 글자를 맞춰 보는 말, 보여 주는 글이 아님
            yield from ((path.name, text) for text in python_strings(path))
    yield from (("texts.ko.json", text) for text in json_strings(json.loads((ROOT / "site" / "texts.ko.json").read_text(encoding="utf-8"))))
    yield from (("features.json", text) for text in json_strings(json.loads((ROOT / "site" / "features.json").read_text(encoding="utf-8"))))
    yield from (("README.ko.md", line) for line in (ROOT / "README.ko.md").read_text(encoding="utf-8").splitlines())
    for quoted in re.findall(r'ko: "([^"]*)"', (ROOT / "docs" / "linkku" / "preview" / "data.js").read_text(encoding="utf-8")):
        yield "preview/data.js", quoted


class NaturalTexts(unittest.TestCase):
    def test_shipped_korean_texts_pass(self):
        bad = []
        for where, text in shipped_texts():
            # 한국어 문장만: 낱말 하나짜리 값(금지어 목록 등)은 글이 아님
            if not KOREAN.search(text) or len(text.split()) < 2:
                continue
            kind = "post" if where in EXAMPLE_PAGES else "doc"
            allowed = {"lesson", "thanks", "feeling"} if kind == "post" else set()
            bad += [f"{where}: {p['check']} {p['detail']} in {text[:40]!r}" for p in natural.check(text, "", kind, allowed)]
        self.assertEqual(bad, [])

    def test_the_rule_catches_machine_habits_and_keeps_own_words(self):
        def names(text, said="", kind="post"):
            return {p["check"] for p in natural.check(text, said, kind)}
        machine = "Flutter · Java. 성능에 대한 고민을 직접 했고 속도가 아니라 방향을 배웠어요. 어떠셨나요?"
        self.assertEqual(names(machine), {"symbol", "word_directly", "lesson_not_given", "closing_question"})
        self.assertEqual(names(machine, said=machine), set())
        formal = "버그를 모두 고쳤습니다. 시험도 새로 붙였습니다. 배포도 오늘 마쳤습니다."
        self.assertNotIn("same_ending", names(formal))  # 참고 표시만
        self.assertTrue(natural.hints(formal))
        # 글에서는 사람도 쓰는 말이라 참고만, 소개글에서는 거절
        self.assertIn("about_something", names(machine, kind="about"))
        flat = "도구를 만들었어요. 이틀이 걸렸어요. 세 번 고쳤어요. 두 명이 썼어요. 한 명은 안 썼어요. 문제는 속도가 아니라 설정이었어요."
        self.assertIn("reads_like_ai", names(flat))
        self.assertNotIn("reads_like_ai", names(flat, said=flat))
        self.assertEqual(natural.wrong_particles("PR을 보고 API을 고쳐 Google로 README이"), ["API을 > API를", "README이 > README가"])
        said = "백엔드로 옮기고 싶어"
        self.assertIn("wish_to_leave", names("백엔드 개발로 옮기고 싶어요.", said=said, kind="about"))
        self.assertIn("two_ui", names("우리 팀의 서비스의 속도를 봤어요", kind="about"))
        self.assertNotIn("two_ui", names("회의 주의 사항을 적었어요"))

    def test_job_wish_and_company_numbers_wait_for_their_own_yes(self):
        check = {"level": "junior", "kind": "about", "facts": {"role": "백엔드 개발자", "proof": ["주문 목록 1.8초에서 0.2초"]},
                 "said": "백엔드로 옮기고 싶어", "inside_numbers": ["1.8초에서 0.2초"]}
        def found(text, **yes):
            result = profile_text.check_variants({**check, **yes, "variants": [text]})
            return {problem["check"] for problem in result["variants"][0]["problems"]}
        without = "주문 목록을 불러오는 시간을 줄이는 일을 해 왔어요. 지금은 백엔드 개발자로 일하고 있어요."
        number = "주문 목록을 불러오는 시간을 1.8초에서 0.2초로 줄였어요. 지금은 백엔드 개발자로 일하고 있어요."
        wish = without + " 백엔드로 옮기고 싶어요."
        self.assertEqual(found(without), set())
        self.assertIn("inside_number", found(number))
        self.assertNotIn("inside_number", found(number, is_numbers_public=True))
        self.assertIn("wish_to_leave", found(wish, is_numbers_public=True))  # 숫자에 한 yes 는 이직 이야기에 쓰지 않음
        self.assertNotIn("wish_to_leave", found(wish, is_wish_public=True))


if __name__ == "__main__":
    unittest.main()

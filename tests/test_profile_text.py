"""Headline and About: plan asks for the level; check catches made-up numbers and titles, long first sentence, banner repeat, wrong variant count; examples pass"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin"
sys.path.insert(0, str(ROOT / "scripts"))
from linkedin_ops import profile_text  # noqa: E402

EXAMPLES = json.loads((ROOT / "scripts" / "linkedin_ops" / "profile_text_examples.json").read_text(encoding="utf-8"))
EXAMPLES_PAGE = (ROOT / "references" / "profile-text-examples.md").read_text(encoding="utf-8")
JUNIOR = next(p for p in EXAMPLES if p["level"] == "junior")


def problems_of(kind, variants, facts=None, level="junior", banner_text=""):
    result = profile_text.check_variants({"kind": kind, "level": level, "facts": facts or JUNIOR["facts"], "variants": variants, "banner_text": banner_text})
    return {q["check"] for v in result["variants"] for q in v["problems"]} | {q["check"] for q in result["problems"]}


class ProfileText(unittest.TestCase):
    def test_every_example_passes_and_is_on_the_examples_page(self):
        self.assertEqual({p["level"] for p in EXAMPLES}, {"beginner", "junior", "senior"})
        for person in EXAMPLES:
            for kind in ("headline", "about"):
                result = profile_text.check_variants({"kind": kind, "level": person["level"], "facts": person["facts"], "variants": person[kind]})
                self.assertTrue(result["ok"], (person["level"], kind, result))
                for text in person[kind]:
                    self.assertIn(text, EXAMPLES_PAGE)

    def test_plan_needs_a_level_and_asks_when_proof_is_missing(self):
        self.assertEqual(profile_text.build_plan({"facts": {"role": "개발자"}})["code"], "level_needed")
        plan = profile_text.build_plan({"level": "beginner", "facts": {"role": "컴퓨터공학과 3학년"}, "language": "ko"})
        self.assertTrue(plan["ask_first"])
        self.assertNotIn("variants", plan)

    def test_check_refuses_invented_numbers_titles_and_wrong_shapes(self):
        a, b = JUNIOR["headline"]
        self.assertIn("number_not_in_facts", problems_of("headline", [a.replace("1.8초", "9.9초"), b]))
        self.assertIn("title_not_in_facts", problems_of("headline", ["시니어 백엔드 개발자 | Java, Spring", b]))
        self.assertNotIn("variant_count", problems_of("headline", [a]))  # 근거가 하나면 한 안
        self.assertIn("variant_count", problems_of("headline", [a, b, a]))
        self.assertIn("variants_too_alike", problems_of("headline", [a, a + " "]))
        self.assertIn("banner_repeats_headline", problems_of("headline", ["백엔드 개발자 | Java, Spring, PostgreSQL", b], banner_text="Java, Spring, PostgreSQL"))
        long_first = "아주 긴 첫 문장입니다 " * 15 + "."
        self.assertIn("first_sentence_long", problems_of("about", [long_first + " 주문 목록 응답 1.8초", JUNIOR["about"][1]]))


if __name__ == "__main__":
    unittest.main()

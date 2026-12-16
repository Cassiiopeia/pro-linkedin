"""자랑하기: plan hands over facts and structure; check catches made-up numbers, names, form labels and ads; the examples in references pass
Card and preview run in headless Chrome (skipped when none is installed)"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "pro-linkedin" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from linkedin_ops import brag, brag_card, brag_preview, chrome  # noqa: E402
from png_fixture import write_plain_png  # noqa: E402

EXAMPLES = json.loads((ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_ops" / "brag_examples.json").read_text(encoding="utf-8"))
EXAMPLES_TEXT = (ROOT / "skills" / "pro-linkedin" / "references" / "post-examples.md").read_text(encoding="utf-8")
AWARD_FACTS = {"what": "우수상", "organizer": "예시 캠퍼스 해커톤", "date": "2026-11", "named_people": ["예시 팀원"]}


def has_chrome() -> bool:
    try:
        chrome.executable()
        return True
    except chrome.BrowserError:
        return False


class BragPlanAndCheck(unittest.TestCase):
    def test_plan_gives_facts_structure_and_section_but_no_text(self):
        plan = brag.build_plan({"type": "award", "facts": AWARD_FACTS})
        self.assertTrue(plan["ok"])
        self.assertNotIn("post", plan)
        self.assertEqual(plan["section_entry"]["section"], "honors_awards")
        self.assertTrue(plan["ask_for_better_post"])  # moment, hard, learned are still missing
        missing = brag.build_plan({"type": "award", "facts": {"what": "x"}})
        self.assertEqual(missing["missing"], ["organizer"])

    def test_unused_fact_keys_are_named_in_a_warning(self):
        self.assertEqual(brag.fact_warnings({"what": "x", "team": "3", "named_people": []}), [])
        self.assertIn("facts.title", brag.fact_warnings({"what": "x", "title": "y"})[0])
        self.assertEqual(brag.clean_facts({"team": 3})["team"], "3")

    def test_dates_are_written_in_korean(self):
        self.assertEqual([brag.format_date_ko(d) for d in ("2026-11", "2026-11-03", "2026", "상시")], ["2026년 11월", "2026년 11월 3일", "2026년", "상시"])

    def test_every_example_passes_and_is_written_in_the_examples_reference(self):
        self.assertEqual({e["type"] for e in EXAMPLES}, set(brag.load_types()["types"]))
        for example in EXAMPLES:
            verdict = brag.check_text(example["text"], brag.clean_facts(example["facts"]))
            self.assertTrue(verdict["ok"], (example["type"], verdict["problems"]))
            self.assertIn(example["text"], EXAMPLES_TEXT)

    def test_check_catches_made_up_numbers_names_form_labels_and_ads(self):
        def problems(text):
            return {p["check"] for p in brag.check_text(text, brag.clean_facts(AWARD_FACTS))["problems"]}
        body = "마감 전날 밤, 로그인이 또 안 됐습니다.\n\n예시 캠퍼스 해커톤에서 우수상을 받았습니다. 어려운 점은 로그인이었고, 작은 단위로 나눠 확인하는 법을 많이 배웠습니다. 끝까지 함께한 분들께 감사합니다. 앞으로도 천천히 하나씩 만들어 보겠습니다."
        self.assertEqual(problems(body), set())
        self.assertIn("number_not_in_facts", problems(body + " 참가팀 200곳 중 받았습니다."))
        self.assertIn("person_not_named", problems(body + " 김가상님 덕분입니다."))
        self.assertIn("reads_like_a_form", problems("한 일: 앱을 만들었습니다\n" + body))
        self.assertIn("boasting_word", problems(body + " 최고의 결과였습니다."))
        self.assertIn("too_many_emoji", problems(body + " 🎉🎉🎉"))
        self.assertIn("sounds_like_an_ad", problems(body + " Free masterclass, DM me 'START'. Comment YES below, #1 mentor, 10X your career."))
        self.assertIn("length", problems("짧음"))  # 10자 미만만 막힘
        short = brag.check_text("스터디 앱 첫 버전을 마쳤어요.", {"what": "스터디 앱 첫 버전"})
        self.assertEqual((short["ok"], len(short["notes"])), (True, 1))  # 짧아도 사실이면 허용 + 알림
        self.assertIn("link_word_not_given", problems(body + " 그래서 가능했습니다."))
        self.assertIn("filler_not_given", problems(body + " 지금은 첫 버전을 마친 단계예요."))
        self.assertIn("call_to_action_not_given", problems(body + " 여러분의 이야기도 알려 주세요."))


class BragBadInput(unittest.TestCase):
    def test_invalid_json_answers_with_a_next_step(self):
        class Args:
            action, input, out = "check", "-", None
        import io
        real = sys.stdin
        sys.stdin = io.StringIO('{"text": "a\nb"')  # 닫히지 않은 JSON
        try:
            result = brag.brag_command(Args())
        finally:
            sys.stdin = real
        self.assertEqual(result["code"], "bad_input")
        self.assertIn("--input FILE", result["next"])


@unittest.skipUnless(has_chrome(), "no Chrome on this computer")
class BragCardAndPreview(unittest.TestCase):
    def test_card_is_exact_size_and_long_line_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            ground, picture, out = Path(folder, "g.png"), Path(folder, "p.png"), Path(folder, "card.png")
            write_plain_png(ground)
            write_plain_png(picture, rgb=(200, 210, 220))
            card = {"chip": "수상", "headline": "해커톤 우수상", "project": "스터디 그룹 앱", "date": "2026-11", "ground": str(ground), "image": str(picture)}
            result = brag_card.render_card(card, str(out))
            self.assertTrue(result["ok"], result)
            self.assertEqual(tuple(result["size"]), (1200, 627))
            too_long = brag_card.render_card({**card, "headline": "아주 아주 길고 길고 길고 길고 긴 결과 한 줄입니다 정말 정말 길어요 그리고 더 깁니다"}, None)
            self.assertFalse(too_long["ok"])

    def test_preview_is_refused_when_the_post_fails_and_built_when_it_passes(self):
        example = EXAMPLES[0]
        refused = brag_preview.build_preview({"type": "award", "facts": example["facts"], "text": example["text"] + " 참가 500팀 중입니다."}, None)
        self.assertFalse(refused["ok"])
        with tempfile.TemporaryDirectory() as folder:
            built = brag_preview.build_preview({"type": "award", "facts": example["facts"], "text": example["text"]}, str(Path(folder, "p")))
            self.assertTrue(built["ok"], built)
            html = Path(built["html"]).read_text(encoding="utf-8")
            self.assertIn("수상 경력", html)
            self.assertNotIn("honors_awards", html)  # no internal keys on the page


if __name__ == "__main__":
    unittest.main()

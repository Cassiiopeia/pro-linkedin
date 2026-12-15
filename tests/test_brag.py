"""Brag plan: every post type gives post + section entry; missing facts are asked; invented numbers and ads are caught"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import brag  # noqa: E402

FACTS_BY_TYPE = {
    "award": {"what": "우수상", "organizer": "예시 캠퍼스 해커톤", "how": "스터디 그룹 앱을 3인 팀으로 제출했습니다", "date": "2026-11"},
    "launch": {"what": "스터디 그룹 앱", "how": "Flutter로 화면을 만들었습니다", "link": "https://example.org/app"},
    "certificate": {"what": "예시 SQL 자격증", "organizer": "예시기관", "date": "2026-03"},
    "job": {"what": "백엔드 개발자", "organizer": "예시스튜디오", "date": "2027-01"},
    "talk": {"what": "느린 쿼리 고치기", "organizer": "예시 밋업", "link": "https://example.org/talk"},
    "lesson": {"what": "배포 전 확인 목록", "hard": "처음엔 빠뜨린 항목이 많았습니다"},
}
SECTION_BY_TYPE = {"award": "honors_awards", "launch": "featured", "certificate": "licenses_certifications",
                   "job": "experience", "talk": "featured", "lesson": None}


class BragPlan(unittest.TestCase):
    def test_every_type_gives_post_and_matching_section(self):
        for type_name, facts in FACTS_BY_TYPE.items():
            for language in ("ko", "en"):
                plan = brag.build_plan({"type": type_name, "language": language, "facts": facts, "card": {"text": facts["what"][:8]}})
                self.assertTrue(plan["ok"], (type_name, language, plan))
                self.assertIn(facts["what"], plan["post"]["text"])
                section = plan["section_entry"]
                self.assertEqual(section["section"] if section else None, SECTION_BY_TYPE[type_name])
                self.assertEqual(len(plan["steps"]), 2 if section else 1)

    def test_missing_facts_are_asked_and_nothing_is_written(self):
        plan = brag.build_plan({"type": "award", "language": "ko", "facts": {"what": "우수상"}})
        self.assertEqual(plan["code"], "brag_facts_missing")
        self.assertEqual(plan["missing"], ["organizer"])
        self.assertNotIn("post", plan)

    def test_people_are_tagged_only_when_named_and_numbers_are_never_invented(self):
        plan = brag.build_plan({"type": "launch", "facts": {"what": "앱", "named_people": ["예시 팀원"]}})
        self.assertEqual(plan["post"]["tagged_people"], ["예시 팀원"])
        self.assertEqual(brag.build_plan({"type": "launch", "facts": {"what": "앱"}})["post"]["tagged_people"], [])
        self.assertEqual(brag._invented_numbers("사용자 10,000명", {"what": "앱"}), ["10,000"])
        self.assertEqual(brag._invented_numbers("사용자 12명", {"how": "팀원 12명"}), [])

    def test_ad_like_facts_and_long_card_text_need_changes(self):
        ad = brag.build_plan({"type": "launch", "facts": {"what": "10X your career course", "how": "Free masterclass, DM me 'START'. Comment YES below, #1 mentor"}})
        self.assertIn("sounds_like_an_ad", ad["warnings"])
        long_card = brag.build_plan({"type": "launch", "facts": {"what": "앱"}, "card": {"text": "하나 둘 셋 넷 다섯 여섯"}})
        self.assertEqual(long_card["code"], "brag_plan_needs_changes")


if __name__ == "__main__":
    unittest.main()

"""Entries plan: add, edit, reorder, delete only when listed; level shortening; numbers need the user's words; thin beginner asks for material"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import profile_entries  # noqa: E402

BUS_APP = {"title": "캠퍼스 버스 앱", "url": "https://example.org/bus", "description": "학생 3,200명이 매일 쓰는 버스 앱의 서버", "source": "학생 3,200명이 매일 씁니다"}
PATCH = {"title": "오픈소스 패치", "url": "https://example.org/patch"}


def actions_of(plan, action=None):
    return [(e["section"], e["action"], e["key"]) for e in plan["entries"] if action in (None, e["action"])]


class ProfileEntries(unittest.TestCase):
    def test_add_edit_reorder_and_delete_only_when_listed(self):
        current = {"featured": [{"title": "캠퍼스 버스 앱", "url": "https://old.example.org"}, PATCH, {"title": "옛 글", "url": "https://example.org/old"}],
                   "skills": ["Java", "Spring"]}
        wanted = {"featured": [PATCH, BUS_APP, {"title": "해커톤 정리", "url": "https://example.org/hack"}], "skills": ["Spring", "Java", "PostgreSQL"]}
        plan = profile_entries.build_plan({"level": "junior", "wanted": wanted, "current": current})
        self.assertTrue(plan["ok"], plan)
        self.assertIn(("featured", "add", "해커톤 정리"), actions_of(plan))
        self.assertIn(("featured", "edit", "캠퍼스 버스 앱"), actions_of(plan))
        self.assertIn(("featured", "reorder", "featured"), actions_of(plan))
        self.assertIn(("skills", "add", "PostgreSQL"), actions_of(plan))
        self.assertFalse(actions_of(plan, "delete"))  # 옛 글 stays: nobody asked to delete it
        edit = next(e for e in plan["entries"] if e["action"] == "edit")
        self.assertEqual(edit["before"]["url"], "https://old.example.org")  # undo data
        removing = profile_entries.build_plan({"level": "junior", "wanted": wanted, "current": current, "remove": {"featured": ["옛 글"]}})
        self.assertEqual(actions_of(removing, "delete"), [("featured", "delete", "옛 글")])
        self.assertTrue(all(not e["proven_on_real_site"] and e["note"] for e in plan["entries"]))

    def test_senior_is_shortened_and_the_rest_is_listed(self):
        featured = [{"title": f"항목 {i}", "url": f"https://example.org/{i}"} for i in range(1, 7)]
        experience = [{"title": "스태프 엔지니어", "company": "예시페이", "bullets": ["하나", "둘", "셋", "넷", "다섯"], "source": "내가 한 일을 말했습니다"}]
        plan = profile_entries.build_plan({"level": "senior", "wanted": {"featured": featured, "experience": experience}})
        self.assertEqual(len(actions_of(plan, "add")), 4 + 1)
        self.assertEqual(len(plan["left_out"]), 2 + 2)
        bullets = next(e for e in plan["entries"] if e["section"] == "experience")["fields"]["bullets"]
        self.assertEqual(bullets, ["하나", "둘", "셋"])

    def test_numbers_need_the_users_words_and_a_thin_beginner_is_asked(self):
        invented = {**BUS_APP, "description": "학생 9,999명이 쓰는 앱"}
        plan = profile_entries.build_plan({"level": "junior", "wanted": {"featured": [invented, PATCH]}})
        self.assertFalse(plan["ok"])
        self.assertEqual([r["item"] for r in plan["refused"]], ["캠퍼스 버스 앱"])
        no_source = profile_entries.build_plan({"level": "junior", "wanted": {"featured": [{"title": "앱", "description": "좋은 앱"}]}})
        self.assertEqual(len(no_source["refused"]), 1)
        thin = profile_entries.build_plan({"level": "beginner", "wanted": {"featured": []}, "current": {"featured": []}})
        self.assertTrue(thin["ask_user"])
        self.assertFalse(thin["entries"])

    def test_skills_above_the_limit_are_left_out(self):
        skills = [f"스킬{i}" for i in range(1, 19)]
        plan = profile_entries.build_plan({"level": "junior", "wanted": {"skills": skills}})
        self.assertEqual(len(actions_of(plan, "add")), 15)
        self.assertEqual(len(plan["left_out"]), 3)

    def test_list_instead_of_section_object_answers_bad_input(self):
        # 입력 모양이 틀리면 트레이스백 대신 안내 (#66)
        import argparse, json, os, tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump({"level": "junior", "remove": []}, handle)
        try:
            answer = profile_entries.entries_command(argparse.Namespace(input=handle.name))
        finally:
            os.unlink(handle.name)
        self.assertEqual(answer["code"], "bad_input")

    def test_unknown_field_is_refused_not_dropped(self):
        # 모르는 칸(lines 등)을 조용히 버리지 않음 (#66)
        plan = profile_entries.build_plan({"level": "junior", "wanted": {"experience": [{"title": "a", "company": "b", "lines": ["x"], "source": "s"}]}})
        self.assertEqual(len(plan["refused"]), 1)
        self.assertIn("unknown field lines", plan["refused"][0]["reason"])


if __name__ == "__main__":
    unittest.main()

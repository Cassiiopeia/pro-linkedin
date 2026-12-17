"""headline and About from the approved list: success, wrong account, one character, hand edits, undo, expiry"""
import json
import os
import sys
import unittest
import urllib.request
from datetime import datetime, timedelta

from fixture_case import ROOT, FixtureCase

sys.path.insert(0, str(ROOT / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import approvals  # noqa: E402

HEADLINE = "Student who builds a study group app"
ABOUT = "I build small apps.\n\nA study group app is the newest one."


class ProfileApplyTexts(FixtureCase):
    def setUp(self):
        os.environ["PRO_LINKEDIN_HOME"] = str(self.home)
        self.mode()
        self.save("headline-edit", "Student")
        self.save("about-edit", "")
        self.count = len(self.state())

    def save(self, kind, value):
        """손으로 사이트에서 고친 것"""
        body = json.dumps({"kind": kind, "value": value}).encode()
        urllib.request.urlopen(urllib.request.Request(self.base + "/__save", data=body, method="POST")).read()

    def written(self):
        return [(row["kind"], row["value"]) for row in self.state()[self.count:]]

    def approve(self, account="fixture-member", hours_ago=0):
        said = (datetime.now().astimezone() - timedelta(hours=hours_ago)).isoformat(timespec="seconds")
        item = lambda number, section, before, after: {"id": number, "section": section, "op": "replace" if before else "add",
                                                       "before": before, "after": after, "answer": "yes", "yes_at": said}
        return approvals.write(account, "profile.json", [item("h", "headline", "Student", HEADLINE), item("a", "about", "", ABOUT)])

    def preview(self):
        return self.call("profile", "apply", "--approved")

    def run_approved(self, *more):
        return self.call("profile", "apply", "--confirm", self.preview()["confirm_code"], *more)

    def test_success_stop_resume_and_undo(self):
        code = self.approve()["code"]
        self.assertEqual(self.preview()["confirm_code"], code)
        stopped = self.run_approved("--stop-after", "1")
        self.assertEqual((stopped["code"], stopped["done"], stopped["left"]), ("forced_stop", [1], [2]), stopped)
        done = self.call("profile", "apply", "--resume")
        self.assertTrue(done["ok"], done)
        self.assertEqual(self.written(), [("headline-edit", HEADLINE), ("about-edit", ABOUT)])
        self.assertEqual(done["entries"][0]["before_value"], {"headline": "Student"})
        self.assertTrue(done["entries"][0]["picture"], done)
        undo = self.call("profile", "apply", "--undo")
        self.assertEqual(len(self.written()), 2)  # 되돌리기도 yes 전에는 아무것도 안 씀
        restored = self.call("profile", "apply", "--confirm", undo["confirm_code"])
        self.assertTrue(restored["ok"], restored)
        self.assertEqual(self.written()[2:], [("about-edit", ""), ("headline-edit", "Student")])

    def test_unknown_labels_and_a_moved_form_are_found_by_the_known_text(self):
        self.approve()
        self.mode("renamed_boxes", "moved_form")  # 소개는 빈 칸: 여러 줄 칸이 하나뿐이라 씀
        done = self.run_approved()
        self.assertTrue(done["ok"], done)
        self.assertEqual(self.written(), [("headline-edit", HEADLINE), ("about-edit", ABOUT)])
        undo = self.call("profile", "apply", "--undo")
        self.assertTrue(self.call("profile", "apply", "--confirm", undo["confirm_code"])["ok"])
        self.assertEqual(self.written()[2:], [("about-edit", ""), ("headline-edit", "Student")])

    def test_two_possible_boxes_stop_before_save_and_keep_the_text(self):
        self.approve()
        code = self.preview()["confirm_code"]
        self.mode("renamed_boxes", "twin_boxes")
        stopped = self.call("profile", "apply", "--confirm", code)
        self.assertEqual(stopped["code"], "selector_drift", stopped)
        self.assertEqual(self.written(), [])
        self.assertTrue(stopped["candidates"], stopped)
        self.assertIn("unchanged", stopped["say"])
        self.assertNotIn("paste", stopped["say"].lower())
        self.assertEqual([row["text"] for row in stopped["by_hand"]], [HEADLINE, ABOUT])

    def test_wrong_account_writes_nothing(self):
        self.approve(account="someone-else")
        self.assertEqual(self.preview()["code"], "wrong_account")
        self.approve()
        code = self.preview()["confirm_code"]
        self.mode("member_other")  # 브라우저에 다른 계정이 로그인된 상태
        stopped = self.call("profile", "apply", "--confirm", code)
        self.assertEqual(stopped["code"], "wrong_account", stopped)
        self.assertEqual(self.written(), [])

    def test_one_character_different_writes_nothing(self):
        record = self.approve()
        record["items"][0]["after"] += "."  # yes 뒤에 글 한 글자가 바뀜
        approvals.path().write_text(json.dumps(record), encoding="utf-8")
        self.assertEqual(self.preview()["code"], "not_approved")
        self.approve()
        code = self.preview()["confirm_code"]
        self.save("headline-edit", "Student.")  # 사이트의 현재 글이 한 글자 다름
        self.count = len(self.state())
        stopped = self.call("profile", "apply", "--confirm", code)
        self.assertEqual(stopped["code"], "changed_since_preview", stopped)
        self.assertEqual((stopped["done"], stopped["left"]), ([], [1, 2]))
        self.assertEqual(self.written(), [])

    def test_an_applied_item_does_not_come_back(self):
        self.approve()
        self.assertTrue(self.run_approved()["ok"])
        again = self.preview()
        self.assertEqual(again["code"], "nothing_supported", again)

    def test_undo_skips_the_text_changed_by_hand(self):
        self.approve()
        self.assertTrue(self.run_approved()["ok"])
        self.save("about-edit", "I rewrote this myself.")
        self.count = len(self.state())
        undo = self.call("profile", "apply", "--undo")
        restored = self.call("profile", "apply", "--confirm", undo["confirm_code"])
        self.assertTrue(restored["ok"], restored)
        self.assertEqual(self.written(), [("headline-edit", "Student")])
        self.assertEqual(restored["skipped"][0]["current"], {"about": "I rewrote this myself."})
        self.assertEqual(restored["skipped"][0]["original"], {"about": ""})

    def test_an_old_yes_and_a_hand_made_plan_are_refused(self):
        self.approve(hours_ago=25)
        self.assertEqual(self.preview()["code"], "approval_expired")
        plan = self.home / "plan.json"
        plan.write_text(json.dumps({"entries": [{"action": "headline-edit", "values": {"headline": "x"}}]}), encoding="utf-8")
        self.assertEqual(self.call("profile", "apply", "--plan", str(plan))["code"], "not_approved")
        self.assertEqual(self.call("prepare", "headline-edit", "--input", str(plan))["code"], "not_approved")
        self.assertEqual(self.written(), [])


if __name__ == "__main__":
    unittest.main()

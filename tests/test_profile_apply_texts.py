"""profile apply for headline and About on the fixture site: one yes, read back, undo, stop and resume, manual edit kept"""
import json
import unittest
import urllib.request

from fixture_case import FixtureCase


ABOUT = "I build small apps.\nA study group app is the newest one."


def plan(headline="Student who builds a study group app", before="Student"):
    return {"entries": [{"action": "headline-edit", "values": {"headline": headline}, "before": {"headline": before}},
                        {"action": "about-edit", "values": {"about": ABOUT}, "before": {"about": ""}}]}


class ProfileApplyTexts(FixtureCase):
    def preview(self, content):
        path = self.home / "plan.json"
        path.write_text(json.dumps(content), encoding="utf-8")
        return self.call("profile", "apply", "--plan", str(path))

    def saved(self):
        return [(row["kind"], row["value"]) for row in self.state()]

    def test_1_apply_stop_resume_read_back_and_undo(self):
        preview = self.preview(plan())
        self.assertTrue(preview["ok"], preview)
        self.assertEqual(preview["entries"][0]["before"], {"headline": "Student"})
        stopped = self.call("profile", "apply", "--confirm", preview["confirm_code"], "--stop-after", "1")
        self.assertEqual(stopped["code"], "forced_stop", stopped)
        self.assertEqual(len(self.saved()), 1)
        done = self.call("profile", "apply", "--resume")
        self.assertTrue(done["ok"], done)
        self.assertTrue(all(row["is_read_back"] for row in done["entries"]), done["entries"])
        self.assertEqual(done["entries"][0]["before_value"], {"headline": "Student"})

        undo = self.call("profile", "apply", "--undo")
        self.assertTrue(undo["ok"], undo)
        self.assertEqual([row["action"] for row in undo["entries"]], ["about-edit", "headline-edit"])
        self.assertEqual(len(self.saved()), 2)  # 되돌리기도 yes 전에는 아무것도 안 함
        self.assertEqual(self.call("profile", "apply", "--confirm", preview["confirm_code"])["code"], "confirm_mismatch")
        restored = self.call("profile", "apply", "--confirm", undo["confirm_code"])
        self.assertTrue(restored["ok"], restored)
        self.assertEqual(self.saved()[2:], [("about-edit", ""), ("headline-edit", "Student")])

    def test_2_a_text_changed_after_the_preview_is_not_overwritten(self):
        preview = self.preview(plan())
        edit = json.dumps({"kind": "headline-edit", "value": "Edited by hand"}).encode()
        urllib.request.urlopen(urllib.request.Request(self.base + "/__save", data=edit, method="POST")).read()
        count = len(self.saved())
        stopped = self.call("profile", "apply", "--confirm", preview["confirm_code"])
        self.assertEqual(stopped["code"], "changed_since_preview", stopped)
        self.assertEqual(stopped["now"], {"headline": "Edited by hand"})
        self.assertEqual(len(self.saved()), count)


if __name__ == "__main__":
    unittest.main()

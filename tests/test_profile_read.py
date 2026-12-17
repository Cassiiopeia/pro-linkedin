"""profile read on the fixture site: private files, a load budget, nothing sent, stop at a check"""
import json
import os
import sys
import unittest

from fixture_case import ROOT, FixtureCase


class ProfileRead(FixtureCase):
    def test_1_reads_everything_within_the_budget_and_sends_nothing(self):
        self.publish("education-add", {"school": "Read School", "start_year": "2018", "end_year": "2022"})
        before = self.state()
        out = self.home / "private"
        result = self.call("profile", "read", "--out", str(out))
        self.assertTrue(result["ok"], result)
        self.assertLessEqual(result["page_loads"], 12)
        self.assertNotIn("Read School", json.dumps(result))  # the answer carries counts, never content
        profile = json.loads((out / "profile.json").read_text(encoding="utf-8"))
        self.assertEqual(profile["about"], "About text")
        self.assertIn("Read School", profile["details"]["education"]["text"])
        self.assertEqual(profile["not_read"], ["certifications"])  # "모두 보기"가 있는데 항목이 없으면 못 읽은 것
        self.assertEqual(profile["contact_links"], ["https://site.example.com/me"])
        saved = b"".join(path.read_bytes() for path in [*out.iterdir(), *self.home.glob("*.json")] if path.is_file())
        for private in (b"secret.person", b"010-0000-9999", b"01000009999", b"Hidden Street", b"hidden-street", b"March 7"):
            self.assertNotIn(private, saved)
        self.assertEqual(profile["sections"]["education"], "read")
        self.assertEqual(profile["sections"]["skills"], "empty")  # not on the first page: no page load for it
        self.assertEqual(self.state(), before)
        if sys.platform != "win32":
            self.assertEqual(os.stat(out).st_mode & 0o777, 0o700)

    def test_2_a_small_budget_leaves_pages_unread(self):
        result = self.call("profile", "read", "--out", str(self.home / "small"), "--max-loads", "2")
        self.assertLessEqual(result["page_loads"], 2)
        profile = json.loads((self.home / "small" / "profile.json").read_text(encoding="utf-8"))
        self.assertIn("not_read", profile["sections"].values())  # "not read" is never "empty"
        self.assertNotEqual(profile["sections"]["honors"], "empty")

    def test_4_a_late_row_of_cards_is_read_to_the_end(self):
        self.mode("carousel")
        out = self.home / "cards"
        done = self.call("profile", "read", "--out", str(out))
        profile = json.loads((out / "profile.json").read_text(encoding="utf-8"))
        self.assertEqual(profile["snapshot"]["featured"], [f"Made-up product {n}" for n in range(1, 7)], profile["sections"])
        self.assertEqual((profile["sections"]["featured"], profile["details"]["featured"]["is_complete"]), ("read", True))
        self.assertIn("seconds", done)
        self.mode()

    def test_3_text_without_a_list_is_never_zero_entries(self):
        sys.path.insert(0, str(ROOT / "skills" / "pro-linkedin" / "scripts"))
        from linkedin_ops import profile_read
        section = {"items": [], "text": "경력\nBackend developer\nExample Company\n2022년 - 현재\n모두 보기"}
        self.assertEqual(profile_read.entries_of(section, "experience"), (["Backend developer\nExample Company\n2022년 - 현재"], False))
        self.assertEqual(profile_read.entries_of({"items": [], "text": "학력"}, "education"), ([], True))
        self.assertEqual(profile_read.entries_of({"items": ["a"], "text": "x"}, "education"), (["a"], True))


if __name__ == "__main__":
    unittest.main()

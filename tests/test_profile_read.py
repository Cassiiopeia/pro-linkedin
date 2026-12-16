"""profile read on the fixture site: private files, a load budget, nothing sent, stop at a check"""
import json
import os
import sys
import unittest

from fixture_case import FixtureCase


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
        self.assertEqual(profile["not_read"], [])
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


if __name__ == "__main__":
    unittest.main()

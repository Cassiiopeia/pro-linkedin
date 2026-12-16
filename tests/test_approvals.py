"""approved.json: only what was said yes to can be applied; any later change voids it"""
import copy
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import approvals  # noqa: E402


class ApprovalsTest(unittest.TestCase):
    def test_a_change_after_the_yes_is_refused(self):
        item = {"id": "headline", "section": "headline", "op": "replace", "before": "old", "after": "new", "answer": "yes", "yes_at": "2026-12-16T10:00:00"}
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"PRO_LINKEDIN_HOME": home}):
            data = approvals.write("made-up-id", "profile.json", [item, {**item, "id": "about", "section": "about"}])
            self.assertEqual(approvals.load()[0]["code"], data["code"])
            for change in (lambda d: d["items"][0].update(after="other"), lambda d: d["items"].pop(), lambda d: d.update(account="someone-else"),
                           lambda d: d["items"].reverse(), lambda d: d["items"][0].update(answer="later")):
                broken = copy.deepcopy(data)
                change(broken)
                self.assertIsNotNone(approvals.problem(broken))


if __name__ == "__main__":
    unittest.main()

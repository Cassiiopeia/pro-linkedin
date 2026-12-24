"""approved.json: only what was said yes to can be applied; any later change voids it"""
import copy
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import approvals, history, load_guard, store  # noqa: E402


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

    def test_the_daily_limit_opens_only_as_far_as_the_user_allowed(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"PRO_LINKEDIN_HOME": home}):
            settings, now = store.settings(), time.time()
            for number in range(settings["daily_limit"]):
                history.record_submit(now - 7200 + number)
            self.assertTrue(history.pacing_refusal(settings, False)["ask_user"])
            self.assertEqual("needs_yes", history.limit_command(SimpleNamespace(action="allow", said=" ", count=1, pages=None))["code"])
            history.limit_command(SimpleNamespace(action="allow", said="이번만 올려줘", count=1, pages=None))
            self.assertIsNone(history.pacing_refusal(settings, False))
            self.assertIsNotNone(history.pacing_refusal(settings, False, now + 3700))  # 1시간 뒤 만료
            history.record_submit(now - 600)
            self.assertEqual("daily_limit_reached", history.pacing_refusal(settings, False)["code"])
            load_guard.record_loads(load_guard.DAILY_PAGE_LOAD_CEILING, now - 60)
            self.assertEqual("page_load_ceiling", load_guard.refusal()["code"])
            history.limit_command(SimpleNamespace(action="allow", said="더 열어도 돼", count=1, pages=2))
            self.assertEqual(2, load_guard.loads_left())
            self.assertEqual("page_load_ceiling", load_guard.refusal(now + 3700)["code"])


if __name__ == "__main__":
    unittest.main()

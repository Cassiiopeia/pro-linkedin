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

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkku" / "scripts"))
from linkedin_ops import approvals, history, limits, load_guard, store  # noqa: E402


class ApprovalsTest(unittest.TestCase):
    def test_a_change_after_the_yes_is_refused(self):
        item = {"id": "headline", "section": "headline", "op": "replace", "before": "old", "after": "new", "answer": "yes", "yes_at": "2026-12-16T10:00:00"}
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"PRO_LINKKU_HOME": home}):
            data = approvals.write("made-up-id", "profile.json", [item, {**item, "id": "about", "section": "about"}])
            self.assertEqual(approvals.load()[0]["code"], data["code"])
            for change in (lambda d: d["items"][0].update(after="other"), lambda d: d["items"].pop(), lambda d: d.update(account="someone-else"),
                           lambda d: d["items"].reverse(), lambda d: d["items"][0].update(answer="later")):
                broken = copy.deepcopy(data)
                change(broken)
                self.assertIsNotNone(approvals.problem(broken))

    def test_the_daily_limit_opens_only_as_far_as_the_user_allowed(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"PRO_LINKKU_HOME": home}):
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
            load_guard.record_loads(load_guard.daily_ceiling(), now - 60)
            self.assertEqual("page_load_ceiling", load_guard.refusal()["code"])
            history.limit_command(SimpleNamespace(action="allow", said="더 열어도 돼", count=1, pages=2))
            self.assertEqual(2, load_guard.loads_left())
            self.assertEqual("page_load_ceiling", load_guard.refusal(now + 3700)["code"])

    def test_a_temporary_limit_ends_by_itself_and_a_wrong_value_falls_back_to_the_default(self):
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"PRO_LINKKU_HOME": home}):
            store.change_setting("daily_limit", "20")
            store.change_setting("daily_limit", "100", "today")
            data = store.limit_states()[0]["daily_limit"]
            self.assertEqual((100, 20), (data["value"], data["before"]))
            later = limits.read({"limits": {"daily_limit": {"value": 100, "until": data["until"], "before": 20}}}, now=time.time() + 90000)
            self.assertEqual(20, later[0]["daily_limit"]["value"])
            states, problems = limits.read({"limits": {"daily_limit": 5000}})
            self.assertEqual((10, 1), (states["daily_limit"]["value"], len(problems)))


if __name__ == "__main__":
    unittest.main()

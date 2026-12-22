"""A run that dies right after the final press is not sent again by `--resume`"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import browser, commands, profile_apply, profile_apply_approved, store  # noqa: E402


class DiesAfterThePress(unittest.TestCase):
    def test_resume_does_not_press_again(self):
        state = {"code": "c", "page_loads": 0, "seconds": 0, "entries": [{"n": 1, "action": "post", "status": "pending", "values": {"text": "hello"}}]}
        submits = []

        def submit(args):
            submits.append(args)
            raise KeyboardInterrupt  # 누른 직후 프로세스 종료

        with mock.patch.dict(os.environ, {"PRO_LINKEDIN_HOME": tempfile.mkdtemp()}), \
                mock.patch.object(profile_apply_approved, "run_refusal", return_value=None), \
                mock.patch.object(profile_apply, "_wait_for_pace", return_value=None), \
                mock.patch.object(commands, "prepare_command", return_value={"draft": "d"}), \
                mock.patch.object(commands, "fill_command", return_value={"ok": True, "confirm_code": "x"}), \
                mock.patch.object(commands, "submit_command", submit), \
                mock.patch.object(commands, "read_command", return_value={"posts": []}):
            store.write_json(profile_apply._state_path(), state)
            with self.assertRaises(KeyboardInterrupt):
                profile_apply.apply("c", False, None)
            answer = profile_apply.apply(None, True, None)
        self.assertEqual(len(submits), 1)
        self.assertEqual(answer["code"], "entry_unknown")


class OnlyAfterAYes(unittest.TestCase):
    def test_resume_needs_a_yes_and_a_yes_reaches_the_form(self):
        def engine(plan, timeout=120):
            return {"ok": True, "url_path": "/feed/", "matched": {}, "switches": {}, "pressed": True, "confirmed": True, "posts": []}

        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"PRO_LINKEDIN_HOME": home}), \
                mock.patch.object(browser, "run_engine", engine), mock.patch.object(profile_apply, "_wait_for_pace", return_value=None):
            code = profile_apply.preview([{"action": "post", "values": {"text": "hello"}}])["confirm_code"]
            self.assertEqual(profile_apply.apply(None, True, None)["code"], "not_confirmed")
            self.assertEqual(profile_apply.apply(code, False, None)["done"], [1])


if __name__ == "__main__":
    unittest.main()

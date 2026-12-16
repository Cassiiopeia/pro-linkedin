"""profile apply killed right after the final press: a resume never presses the same entry again"""
import json
import os
import signal
import subprocess
import sys
import time
import unittest
from datetime import datetime

from fixture_case import CLI, ROOT, FixtureCase


class ProfileApplyKilled(FixtureCase):
    def kill_during(self, mode, confirm_code, is_reached):
        """사이트가 답하지 않는 순간에 실행 전체(엔진 포함)를 죽임"""
        self.mode(mode)
        group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
        run = subprocess.Popen([sys.executable, str(CLI), "profile", "apply", "--confirm", confirm_code],
                               env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **group)
        for _ in range(600):
            if is_reached():
                break
            time.sleep(0.1)
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(run.pid)], capture_output=True)
        else:
            os.killpg(run.pid, signal.SIGKILL)
        run.wait()
        self.mode()
        for lock in self.home.rglob("action.lock"):  # 죽은 실행의 잠금: 시간이 지나 풀린 상태
            lock.unlink()

    def post_preview(self, text):
        plan = self.home / "plan.json"
        plan.write_text(json.dumps({"entries": [{"action": "post", "values": {"text": text}}]}), encoding="utf-8")
        return self.call("profile", "apply", "--plan", str(plan))

    def test_a_post_that_is_there_is_not_posted_again(self):
        count = len(self.state())
        code = self.post_preview("Killed after the press")["confirm_code"]
        self.kill_during("hang_after_save", code, lambda: len(self.state()) > count)
        again = self.call("profile", "apply", "--resume")
        self.assertTrue(again["ok"], again)
        self.assertEqual(len(self.state()), count + 1)

    def test_a_post_that_is_not_found_stops_and_asks(self):
        count = len(self.state())
        code = self.post_preview("Killed before it was saved")["confirm_code"]
        state_file = lambda: any('"unknown"' in path.read_text(encoding="utf-8") for path in self.home.rglob("current.json"))
        self.kill_during("hang_before_save", code, state_file)
        again = self.call("profile", "apply", "--resume")
        self.assertEqual(again["code"], "entry_unknown", again)
        self.assertEqual(len(self.state()), count)

    def test_a_text_that_was_saved_is_not_saved_again(self):
        sys.path.insert(0, str(ROOT / "skills" / "pro-linkedin" / "scripts"))
        from linkedin_ops import approvals
        os.environ["PRO_LINKEDIN_HOME"] = str(self.home)
        approvals.write("fixture-member", "profile.json", [{"id": "h", "section": "headline", "op": "replace", "before": "Student",
                        "after": "Builder", "answer": "yes", "yes_at": datetime.now().astimezone().isoformat()}])
        count = len(self.state())
        code = self.call("profile", "apply", "--approved")["confirm_code"]
        self.kill_during("hang_after_save", code, lambda: len(self.state()) > count)
        again = self.call("profile", "apply", "--resume")
        self.assertTrue(again["ok"], again)
        self.assertEqual(len(self.state()), count + 1)


if __name__ == "__main__":
    unittest.main()

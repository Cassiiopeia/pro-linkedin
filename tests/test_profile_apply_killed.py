"""profile apply killed right after the final press: a resume never presses the same entry again"""
import json
import os
import signal
import subprocess
import sys
import time
import unittest

from fixture_case import CLI, FixtureCase


class ProfileApplyKilled(FixtureCase):
    def test_a_resume_after_a_kill_does_not_post_twice(self):
        plan = self.home / "plan.json"
        plan.write_text(json.dumps({"entries": [{"action": "post", "values": {"text": "Killed after the press"}}]}), encoding="utf-8")
        preview = self.call("profile", "apply", "--plan", str(plan))
        self.mode("hang_after_save")
        # 실행 전체(엔진 포함)를 한 번에 끝내기 위한 별도 프로세스 묶음
        group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
        run = subprocess.Popen([sys.executable, str(CLI), "profile", "apply", "--confirm", preview["confirm_code"]],
                               env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **group)
        for _ in range(600):
            if self.state():
                break
            time.sleep(0.1)
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(run.pid)], capture_output=True)
        else:
            os.killpg(run.pid, signal.SIGKILL)
        run.wait()
        self.mode()
        self.assertEqual(len(self.state()), 1)
        for lock in self.home.rglob("action.lock"):  # 죽은 실행의 잠금: 시간이 지나 풀린 상태
            lock.unlink()
        again = self.call("profile", "apply", "--resume")
        self.assertEqual(len(self.state()), 1, again)
        self.assertEqual(again["code"], "entry_unknown", again)


if __name__ == "__main__":
    unittest.main()

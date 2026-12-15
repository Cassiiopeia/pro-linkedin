"""profile apply on the fixture site: five entries, one yes, read-back, undo data, page loads, stop and resume"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
from free_port import free_port

PORT = free_port()
BASE = f"http://127.0.0.1:{PORT}"
PLAN = {"entries": [
    {"action": "post", "values": {"text": "Apply test post: a launch note"}},
    {"action": "award-add", "values": {"title": "Apply Award", "issuer": "Apply Org", "month": "12", "year": "2026"}},
    {"action": "cert-add", "values": {"name": "Apply Certificate", "organization": "Apply Issuer", "month": "3", "year": "2026"}},
    {"action": "education-add", "values": {"school": "Apply School", "degree": "BSc", "start_year": "2018", "end_year": "2022"}},
    {"action": "featured-add", "values": {"title": "Apply Featured", "url": "https://example.org/launch", "description": "pinned"}}]}


class ProfileApply(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = Path(tempfile.mkdtemp())
        cls.env = {**os.environ, "PRO_LINKEDIN_HOME": str(cls.home), "PRO_LINKEDIN_BASE_URL": BASE, "PYTHONIOENCODING": "utf-8"}
        cls.server = subprocess.Popen([sys.executable, str(ROOT / "tests" / "fixture_site.py"), str(PORT)])
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/__state", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        cls.call("config", "set", "--key", "headed", "--value", "off")
        cls.call("config", "set", "--key", "expected_account", "--value", "fixture-member")
        cls.plan_file = cls.home / "plan.json"
        cls.plan_file.write_text(json.dumps(PLAN), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.call("close")
        cls.server.terminate()
        cls.server.wait()
        shutil.rmtree(cls.home, ignore_errors=True)

    @classmethod
    def call(cls, *args):
        done = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=cls.env, timeout=600)
        if not done.stdout.strip():
            raise AssertionError(f"no output from {args[:2]}: {done.stderr.strip()[-600:]}")
        return json.loads(done.stdout.strip().splitlines()[-1])

    def state(self):
        return json.loads(urllib.request.urlopen(BASE + "/__state").read())

    def mode(self, *names):
        urllib.request.urlopen(f"{BASE}/__mode?" + "&".join(names)).read()

    def test_1_stop_at_a_check_and_resume_from_the_saved_plan(self):
        preview = self.call("profile", "apply", "--plan", str(self.plan_file))
        self.assertTrue(preview["ok"], preview)
        self.assertEqual(self.call("profile", "apply", "--confirm", "deadbeef")["code"], "confirm_mismatch")
        self.mode("protection")
        stopped = self.call("profile", "apply", "--confirm", preview["confirm_code"])
        self.assertEqual(stopped["code"], "protection_check", stopped)
        self.assertEqual(stopped["left"], [1, 2, 3, 4, 5])
        self.assertIn("security check", stopped["next"])
        self.mode()
        self.assertEqual(self.state(), [])
        # the day off: a resume is refused before any page opens
        paused = self.call("profile", "apply", "--resume")
        self.assertEqual(paused["code"], "paused_after_check", paused)
        self.assertEqual(self.state(), [])
        for pause in self.home.rglob("paused-until.json"):
            pause.unlink()
        done = self.call("profile", "apply", "--resume")
        self.assertTrue(done["ok"], done)
        self.assertEqual(done["left"], [])
        self.assertTrue(all(row["is_read_back"] for row in done["entries"]), done["entries"])
        self.assertEqual([e["kind"] for e in self.state()], ["post", "award", "cert", "education", "featured"])

    def test_2_a_finished_plan_sends_nothing_twice(self):
        state_before = self.state()
        again = self.call("profile", "apply", "--resume")
        self.assertTrue(again["ok"], again)
        self.assertEqual(self.state(), state_before)
        undo = {row["n"]: row["undo"]["action"] for row in again["entries"]}
        self.assertEqual(undo, {1: "post-delete", 2: "award-delete", 3: "cert-delete", 4: "education-delete", 5: "featured-delete"})
        self.assertGreater(again["page_loads_24h"], 5)


if __name__ == "__main__":
    unittest.main()

"""Sign-in asks which account when nothing was chosen, on the fixture site with a fake keychain"""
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


class SignInChoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = Path(tempfile.mkdtemp())
        cls.env = {**os.environ, "PRO_LINKEDIN_HOME": str(cls.home), "PRO_LINKEDIN_BASE_URL": BASE,
                   "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(ROOT / "tests"),
                   "PYTHON_KEYRING_BACKEND": "fake_keyring.FileKeyring",
                   "FAKE_KEYRING_FILE": str(cls.home / "keys.json")}
        cls.server = subprocess.Popen([sys.executable, str(ROOT / "tests" / "fixture_site.py"), str(PORT)])
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/__state", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        cls.call("config", "set", "--key", "headed", "--value", "off")

    @classmethod
    def tearDownClass(cls):
        cls.call("close")
        cls.server.terminate()
        cls.server.wait()
        shutil.rmtree(cls.home, ignore_errors=True)

    @classmethod
    def call(cls, *args):
        done = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=cls.env, timeout=300)
        if not done.stdout.strip():
            raise AssertionError(f"no output from {args[:2]}: {done.stderr.strip()[-600:]}")
        return json.loads(done.stdout.strip().splitlines()[-1])

    def store_account(self, name):
        source = self.home / "entry.json"
        source.write_text(json.dumps({"user": "sam.example@example.invalid", "password": "not-a-real-password"}))
        self.assertTrue(self.call("cred", "set", name, "--from-file", str(source))["ok"])

    def mode(self, name=""):
        urllib.request.urlopen(f"{BASE}/__mode?{name}").read()

    def test_asks_until_an_answer_is_given(self):
        self.mode()
        self.assertEqual(self.call("login", "--wait", "0")["code"], "risk_not_acknowledged")  # 위험을 듣기 전에는 창도 안 엶
        self.assertEqual(self.call("login", "--accept-risk")["code"], "ok")  # an open session needs no question
        self.mode("signed_out")
        stale = self.call("status")  # the window still shows the old signed-in page
        self.assertEqual((stale["session"], stale["is_logged_in"]), ("signed_out", False), stale)
        asked = self.call("login", "--wait", "0")
        self.assertEqual(asked["code"], "account_not_chosen", asked)
        self.assertIn("ask_user", asked)
        self.assertIn("--method manual", asked["choices"][-1]["command"])
        self.store_account("work")
        self.store_account("home")
        asked = self.call("login", "--method", "google", "--wait", "0")  # two stored: which one?
        self.assertEqual(asked["code"], "account_not_chosen", asked)
        self.assertIn("work, home", asked["ask_user"])
        self.assertNotIn("sam.example", json.dumps(asked))
        missing = self.call("login", "--method", "password", "--account", "other", "--wait", "0")
        self.assertEqual(missing["code"], "credential_missing", missing)
        self.assertIn("cred set other", missing["next"])
        by_hand = self.call("login", "--method", "manual", "--wait", "0")
        self.assertEqual(by_hand["code"], "sign_in_yourself", by_hand)
        self.assertEqual(self.call("login", "--wait", "0")["code"], "sign_in_yourself")  # the answer is kept
        self.assertEqual(self.call("login", "--ask")["code"], "account_not_chosen")
        self.assertEqual(self.call("login", "--account", "work")["code"], "bad_args")
        self.mode()


if __name__ == "__main__":
    unittest.main()

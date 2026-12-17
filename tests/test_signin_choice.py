"""Sign-in: the person's own window first, stored sign-ins on request; fixture site, fake keychain"""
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

    def mode(self, *names):
        urllib.request.urlopen(f"{BASE}/__mode?" + "&".join(names)).read()

    def test_2_the_window_opens_and_the_sign_in_is_noticed(self):
        self.mode()
        self.assertEqual(self.call("login")["code"], "ok")  # an open session needs nothing
        self.mode("signed_out")
        stale = self.call("status")  # the window still shows the old signed-in page
        self.assertEqual((stale["session"], stale["is_logged_in"]), ("signed_out", False), stale)
        opened = self.call("login")
        self.assertEqual(opened["code"], "sign_in_yourself", opened)
        for way in ("Google", "Microsoft", "Apple", "이메일"):
            self.assertIn(way, opened["ask_user"]["ko"])
        self.assertIn("login --wait", opened["next"])
        self.assertEqual(self.call("login", "--wait", "1")["code"], "sign_in_yourself")  # still typing

    def test_1_waits_until_the_person_is_in(self):
        self.mode("signs_in", "signed_out")
        self.call("browser", "shot")
        self.assertEqual(self.call("login")["code"], "sign_in_yourself")
        self.mode("signs_in")
        self.assertTrue(self.call("login", "--wait", "20")["ok"])
        self.mode()

    def test_3_stored_sign_ins_are_offered_on_request(self):
        self.mode("signed_out")
        self.assertEqual(self.call("login", "--ask")["choices"][0]["method"], "manual")
        self.store_account("work")
        self.store_account("home")
        asked = self.call("login", "--method", "google", "--wait", "0")  # two stored: which one?
        self.assertEqual(asked["code"], "account_not_chosen", asked)
        self.assertIn("work, home", asked["ask_user"])
        self.assertNotIn("sam.example", json.dumps(asked))
        missing = self.call("login", "--method", "password", "--account", "other", "--wait", "0")
        self.assertEqual(missing["code"], "credential_missing", missing)
        self.assertIn("cred set other", missing["next"])
        self.assertEqual(self.call("login", "--method", "manual")["code"], "sign_in_yourself")
        self.assertEqual(self.call("login", "--account", "work")["code"], "bad_args")
        self.mode()


if __name__ == "__main__":
    unittest.main()

"""First run: doctor names the missing credential and the exact command; cred check has its own code (fake keychain)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


class FirstRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = Path(tempfile.mkdtemp())
        cls.env = {**os.environ, "PRO_LINKEDIN_HOME": str(cls.home), "PYTHONIOENCODING": "utf-8",
                   "PYTHON_KEYRING_BACKEND": "fake_keyring.FileKeyring", "FAKE_KEYRING_FILE": str(cls.home / "keys.json"),
                   "PYTHONPATH": str(ROOT / "tests")}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.home, ignore_errors=True)

    def call(self, *args):
        done = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=self.env, timeout=120)
        self.assertTrue(done.stdout.strip(), done.stderr[-500:])
        return json.loads(done.stdout.strip().splitlines()[-1])

    def test_doctor_and_cred_check_follow_the_stored_credential(self):
        self.assertTrue(self.call("doctor")["ok"])  # manual sign-in needs no credential
        self.call("config", "set", "--key", "signin_method", "--value", "google")
        chosen = self.call("doctor")
        self.assertEqual(chosen["code"], "credential_not_chosen", chosen)
        self.assertIn("ask_user", chosen)
        self.call("config", "set", "--key", "credential", "--value", "google")
        missing = self.call("doctor")
        self.assertEqual(missing["code"], "credential_missing", missing)
        self.assertIn("cred set google", missing["next"])
        self.assertIn(str(CLI), missing["next"])  # a path that can be pasted as it is
        check = self.call("cred", "check", "google")
        self.assertEqual((check["code"], check["ok"]), ("credential_missing", False), check)
        self.assertIn("cred set google", check["next"])
        source = self.home / "entry.json"
        source.write_text(json.dumps({"user": "sam.example@example.invalid", "password": "not-a-real-password"}))
        self.assertTrue(self.call("cred", "set", "google", "--from-file", str(source))["ok"])
        self.assertTrue(self.call("cred", "check", "google")["ok"])
        ready = self.call("doctor")
        self.assertTrue(ready["ok"], ready)
        self.assertIn(str(CLI), ready["cli"])
        self.assertNotIn("not-a-real-password", json.dumps(ready) + json.dumps(check))


if __name__ == "__main__":
    unittest.main()

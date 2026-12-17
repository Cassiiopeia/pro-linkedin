"""Base of the tests that run the CLI against the fixture site: own port, own home folder, headless browser"""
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

from free_port import free_port

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


class FixtureCase(unittest.TestCase):
    SITE = "fixture_site.py"  # another test site: name its file here

    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.home = Path(tempfile.mkdtemp())
        cls.env = {**os.environ, "PRO_LINKEDIN_HOME": str(cls.home), "PRO_LINKEDIN_BASE_URL": cls.base, "PYTHONIOENCODING": "utf-8"}
        cls.server = subprocess.Popen([sys.executable, str(ROOT / "tests" / cls.SITE), str(cls.port)])
        cls.addClassCleanup(cls.server.kill)  # a failing setUpClass must not leave the server holding the test run open
        for _ in range(50):
            try:
                urllib.request.urlopen(cls.base + "/__state", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        cls.call("config", "set", "--key", "headed", "--value", "off")
        cls.call("config", "set", "--key", "expected_account", "--value", "fixture-member")

    @classmethod
    def tearDownClass(cls):
        cls.call("close")
        cls.server.terminate()
        cls.server.wait()
        shutil.rmtree(cls.home, ignore_errors=True)

    @classmethod
    def call(cls, *args, stdin=None):
        done = subprocess.run([sys.executable, str(CLI), *args], input=stdin, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=cls.env, timeout=600)
        if not done.stdout.strip():
            raise AssertionError(f"no output from {args[:2]}: {done.stderr.strip()[-600:]}")
        return json.loads(done.stdout.strip().splitlines()[-1])

    @classmethod
    def state(cls):
        return json.loads(urllib.request.urlopen(cls.base + "/__state").read())

    @classmethod
    def mode(cls, *names):
        urllib.request.urlopen(f"{cls.base}/__mode?" + "&".join(names)).read()

    def publish(self, action, fields):
        """prepare > fill > submit with the code the user would have approved"""
        draft = self.call("prepare", action, "--input", "-", stdin=json.dumps(fields))
        self.assertTrue(draft["ok"], draft)
        filled = self.call("fill", draft["draft"])
        if not filled.get("ok", True):
            return filled
        return self.call("submit", draft["draft"], "--confirm", filled["confirm_code"])

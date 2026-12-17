"""The command line starts with the computer's own Python: Playwright lives only in the skill's own environment"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


class StartWithoutPlaywright(unittest.TestCase):
    def test_help_and_settings_work(self):
        blocked = Path(tempfile.mkdtemp())
        (blocked / "playwright.py").write_text("raise ModuleNotFoundError(\"No module named 'playwright'\", name='playwright')\n")
        env = {**os.environ, "PYTHONPATH": str(blocked), "PRO_LINKEDIN_HOME": tempfile.mkdtemp(), "PYTHONIOENCODING": "utf-8"}
        for arguments in (["--help"], ["config", "show"], ["signin", "reset"]):
            done = subprocess.run([sys.executable, str(CLI), *arguments], capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
            self.assertNotIn("playwright", done.stderr, arguments)
            self.assertNotIn("Traceback", done.stderr, arguments)


if __name__ == "__main__":
    unittest.main()

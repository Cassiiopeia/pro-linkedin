"""`view` never opens messages without a yes and never opens an address that acts"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


def view(*arguments: str) -> dict:
    env = {**os.environ, "PRO_LINKEDIN_HOME": tempfile.mkdtemp(), "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run([sys.executable, str(CLI), "view", *arguments], capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=60)
    return json.loads(done.stdout)


class ViewGuards(unittest.TestCase):
    def test_refused_without_opening_a_page(self):
        for arguments in (("messages",), ("profile", "--url", "/in/someone-else/"), ("page", "--url", "/in/someone-else/")):
            answer = view(*arguments)
            self.assertEqual(("needs_confirmation", 0), (answer["code"], answer["page_loads"]), arguments)
            self.assertTrue(answer["ask_user"])
        for url in ("/m/logout/", "/messaging/thread/1/", "/in/me/edit/forms/1/", "https://example.com/feed/"):
            self.assertEqual("bad_args", view("page", "--url", url)["code"], url)


if __name__ == "__main__":
    unittest.main()

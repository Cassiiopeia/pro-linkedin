"""A browser path set by the user must be used or refused, never silently replaced"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import chrome  # noqa: E402
from free_port import free_port  # noqa: E402


class ChromePath(unittest.TestCase):
    def test_bad_explicit_path_is_refused_not_replaced(self):
        with mock.patch.dict(os.environ, {"PRO_LINKEDIN_CHROME": "/nonexistent/chrome"}):
            with self.assertRaises(chrome.BrowserError) as refused:
                chrome.executable()
        self.assertEqual(refused.exception.code, "chrome_path_invalid")

    def test_existing_explicit_path_is_used(self):
        with mock.patch.dict(os.environ, {"PRO_LINKEDIN_CHROME": sys.executable}):
            self.assertEqual(chrome.executable(), sys.executable)

    def test_test_servers_get_free_ports_that_differ(self):
        self.assertNotEqual(free_port(), free_port())


if __name__ == "__main__":
    unittest.main()

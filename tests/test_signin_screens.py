"""Google and LinkedIn sign-in screens against invented fixture pages, English and Korean; no real site"""
import os
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "pro-linkedin" / "scripts"))
from free_port import free_port

PORT = free_port()
BASE = f"http://127.0.0.1:{PORT}"
SECRET = {"user": "sam.example@example.invalid", "password": "not-a-real-password"}


class SignInScreens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["PRO_LINKEDIN_HOME"] = tempfile.mkdtemp()
        cls.server = subprocess.Popen([sys.executable, str(ROOT / "tests" / "fixture_site.py"), str(PORT)])
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/__state", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        from playwright.sync_api import sync_playwright
        cls.playwright = sync_playwright().start()
        from linkedin_ops import chrome, paths, signin, signin_google
        # the same installed Chrome the engine drives: CI has no Playwright-bundled browser
        sandbox = ["--no-sandbox"] if os.environ.get("PRO_LINKEDIN_NO_SANDBOX") else []
        cls.browser = cls.playwright.chromium.launch(executable_path=chrome.executable(), args=sandbox)
        cls.paths, cls.signin, cls.google = paths, signin, signin_google
        signin_google.MINIMUM_SECONDS = 8

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.terminate()
        cls.server.wait()

    def mode(self, *names):
        urllib.request.urlopen(f"{BASE}/__mode?" + "&".join(names)).read()

    def test_passkey_screen_leads_to_the_phone_prompt(self):
        for lang in ("en", "ko"):
            with self.subTest(lang):
                self.mode()
                page = self.browser.new_page()
                page.goto(f"{BASE}/google/passkey?lang={lang}")
                self.assertEqual(self.google.classify(page.url, self.google.page_text(page)), "passkey")
                stopped = self.google.drive(page, SECRET, 0)
                self.assertEqual(stopped["code"], "needs_phone_approval", stopped)
                self.assertIn("/google/phone", page.url)  # password typed, then "Tap Yes on your phone" pressed
                page.close()

    def test_first_step_chooser_picks_the_password_option(self):
        for lang in ("en", "ko"):
            with self.subTest(lang):
                self.mode()
                page = self.browser.new_page()
                page.goto(f"{BASE}/google/first?lang={lang}")
                stopped = self.google.drive(page, SECRET, 0)
                self.assertEqual(stopped["code"], "needs_phone_approval", stopped)
                self.assertIn("/google/phone", page.url)
                page.close()

    def test_approval_closes_the_window_and_the_walk_ends(self):
        self.mode("approve")
        page = self.browser.new_page()
        page.goto(f"{BASE}/feed/")
        with page.expect_popup() as opened:
            page.evaluate(f"window.open('{BASE}/google/passkey?lang=en')")
        self.assertIsNone(self.google.drive(opened.value, SECRET, 30))
        page.close()
        self.mode()

    def test_unknown_screen_names_what_it_saw_without_account_data(self):
        self.mode()
        page = self.browser.new_page()
        page.goto(f"{BASE}/google/nothing?lang=en")
        stopped = self.google.drive(page, SECRET, 0)
        self.assertEqual(stopped["code"], "signin_screen_changed", stopped)
        self.assertIn("path /google/nothing", stopped["error"])
        page.goto(f"{BASE}/google/passkey?lang=en")
        description = self.google.describe(page)
        self.assertNotIn("sam.example", description)
        self.assertIn("Try another way", description)
        page.close()

    def test_linkedin_app_approval_is_its_own_answer_and_sets_no_failure_mark(self):
        self.mode()
        page = self.browser.new_page()
        page.goto(f"{BASE}/login/app-approval/")
        self.assertTrue(self.google.has_linkedin_app_prompt(page))
        waiting = self.signin.wait_for_linkedin(page, BASE, 0)
        self.assertEqual(waiting["code"], "needs_linkedin_app_approval", waiting)
        self.assertFalse(self.paths.work_dir("signin_failed").exists())
        self.mode("app_approved")  # the person approves in the app: the page moves on by itself
        page.goto(f"{BASE}/login/app-approval/")
        self.assertTrue(self.signin.wait_for_linkedin(page, BASE, 15)["ok"])
        page.close()
        self.mode()


if __name__ == "__main__":
    unittest.main()

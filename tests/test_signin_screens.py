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
        signin_google.STUCK_SECONDS = 8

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
                stopped = self.google.drive(page, SECRET)
                self.assertEqual(stopped["code"], "needs_phone_approval", stopped)
                self.assertIn("/google/phone", page.url)  # password typed, then "Tap Yes on your phone" pressed
                page.close()

    def test_first_step_chooser_picks_the_password_option(self):
        for lang in ("en", "ko"):
            with self.subTest(lang):
                self.mode()
                page = self.browser.new_page()
                page.goto(f"{BASE}/google/first?lang={lang}")
                stopped = self.google.drive(page, SECRET)
                self.assertEqual(stopped["code"], "needs_phone_approval", stopped)
                self.assertIn("/google/phone", page.url)
                page.close()

    def test_approval_closes_the_window_and_the_walk_ends(self):
        self.mode("approve")
        page = self.browser.new_page()
        page.goto(f"{BASE}/feed/")
        with page.expect_popup() as opened:
            page.evaluate(f"window.open('{BASE}/google/passkey?lang=en')")
        told = self.google.drive(opened.value, SECRET)  # the person hears about the phone at once
        if told:
            self.assertEqual(told["code"], "needs_phone_approval")
            self.assertIsNone(self.google.drive(opened.value, SECRET, resume_seconds=30))
        page.close()
        self.mode()

    def test_unknown_screen_names_what_it_saw_without_account_data(self):
        self.mode()
        page = self.browser.new_page()
        page.goto(f"{BASE}/google/nothing?lang=en")
        stopped = self.google.drive(page, SECRET)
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
        self.assertTrue(self.signin.wait_for_linkedin(page, BASE, 15, "needs_linkedin_app_approval")["ok"])
        page.close()
        self.mode()

    def test_passkey_offer_after_the_password_is_put_off(self):
        for url, text, kind in (
                ("https://accounts.google.com/v3/signin/speedbump/x", "anything", "offer"),
                ("https://x.invalid/", "빠르게 로그인 패스키를 사용하면 본인 기기인 경우에만 패스키를 만드세요 나중에 계속", "offer"),
                ("https://x.invalid/", "Sign in faster with a passkey Not now Continue", "offer"),
                ("https://x.invalid/", "Use your passkey to confirm it's really you", "passkey")):
            self.assertEqual(self.google.classify(url, text), kind, text)
        page = self.browser.new_page()
        page.goto(f"{BASE}/feed/")
        with page.expect_popup() as opened:
            page.evaluate("window.open('about:blank')")
        opened.value.set_content("<h1>빠르게 로그인</h1><button>계속</button><button onclick='window.close()'>나중에</button>")
        self.assertIsNone(self.google.drive(opened.value, SECRET))
        page.close()

    def test_known_account_is_picked_and_a_rejected_password_stops_at_once(self):
        page = self.browser.new_page()
        page.goto(f"{BASE}/feed/")
        with page.expect_popup() as opened:
            page.evaluate("window.open('about:blank')")
        opened.value.set_content(f"<h1>계정 선택</h1><div role=link onclick='window.close()'>{SECRET['user']}</div>")
        self.assertIsNone(self.google.drive(opened.value, SECRET))
        page.set_content("<p>잘못된 비밀번호입니다.</p><input type=password>")
        started = time.monotonic()
        self.assertEqual(self.google.drive(page, SECRET)["code"], "signin_failed")
        self.assertLess(time.monotonic() - started, 4)
        page.close()

    def test_a_new_step_is_told_at_once_and_a_known_one_is_waited_for(self):
        self.mode()
        page = self.browser.new_page()
        page.goto(f"{BASE}/login/app-approval/")
        started = time.monotonic()
        told = self.signin.wait_for_linkedin(page, BASE, 60)
        self.assertLess(time.monotonic() - started, 3)
        self.assertIn("LinkedIn 앱", told["ask_user"]["ko"])
        self.assertIn("login --wait", told["next"])
        started = time.monotonic()
        again = self.signin.wait_for_linkedin(page, BASE, 3, told["code"])
        self.assertGreaterEqual(time.monotonic() - started, 3)
        self.assertEqual(again["code"], "needs_linkedin_app_approval")
        page.close()

    def test_approved_but_the_window_stands_still(self):
        self.mode()
        page = self.browser.new_context().new_page()
        page.goto(f"{BASE}/login/app-approval/")  # /feed/ answers signed in, this page never moves
        left_behind = page.context.new_page()
        left_behind.goto(f"{BASE}/login/")
        self.assertTrue(self.signin.wait_for_linkedin(page, BASE, 20, "needs_linkedin_app_approval")["ok"])
        self.assertIn("/feed/", page.url)
        self.assertTrue(left_behind.is_closed())
        page.close()

    def test_no_approval_sends_the_prompt_again_at_most_twice(self):
        self.mode("signed_out")
        page = self.browser.new_context().new_page()
        page.route("**/login/app-approval/", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8",
            body="<h1>LinkedIn 앱 확인</h1><button onclick='window.sent=(window.sent||0)+1'>다시 받기</button>"))
        page.goto(f"{BASE}/login/app-approval/")
        self.signin.RESEND_SECONDS = 2
        try:
            for _ in range(3):
                again = self.signin.wait_for_linkedin(page, BASE, 4, "needs_linkedin_app_approval")
                self.assertEqual(again["code"], "needs_linkedin_app_approval")
            self.assertEqual(page.evaluate("window.sent"), 2)
        finally:
            self.signin.RESEND_SECONDS = 60
            page.close()
            self.mode()


if __name__ == "__main__":
    unittest.main()

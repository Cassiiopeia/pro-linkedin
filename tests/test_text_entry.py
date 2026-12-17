"""headline and About entered on one open page, one after the other (the set command's single session)"""
import os
import sys
import unittest

from fixture_case import ROOT, FixtureCase

sys.path.insert(0, str(ROOT / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import browser, chrome, text_entry  # noqa: E402


class TextEntryTest(FixtureCase):
    def test_both_texts_on_one_page(self):
        os.environ.update(PRO_LINKEDIN_HOME=str(self.home), PRO_LINKEDIN_BASE_URL=self.base)
        enter = browser._engine()["enter_profile_text"]
        headline = text_entry.plan("headline-edit", "Student who counts stock", "Student")
        about = text_entry.plan("about-edit", "I build small tools.\n\nStock first.", "")
        chrome.playwright_session()
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            window = playwright.chromium.launch(channel="chrome")
            page = window.new_context().new_page()  # 다시 읽기가 새 탭을 씀
            self.assertEqual([enter(page, headline)["code"], enter(page, about)["code"]], ["ok", "ok"])
            self.assertEqual(enter(page, about)["code"], "already_there")
            stale = enter(page, text_entry.plan("headline-edit", "Another one", "Student"))
            self.assertEqual((stale["code"], stale["pressed"]), ("changed_since_preview", False), stale)
            window.close()
        self.assertEqual([(row["kind"], row["value"]) for row in self.state()],
                         [("headline-edit", "Student who counts stock"), ("about-edit", "I build small tools.\n\nStock first.")])


if __name__ == "__main__":
    unittest.main()

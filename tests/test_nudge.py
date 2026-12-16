"""글감 제안(nudge): 기본 꺼짐, 켜면 한 줄, 세션 1회·하루 1회·주 3회, 글 올린 뒤 침묵, 같은 일 두 번 없음, 뺀 종류, 회사·비공개는 허락 뒤"""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import backlog, nudge  # noqa: E402

TODAY = dt.date(2026, 12, 16)


class Nudge(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        os.environ["PRO_LINKEDIN_HOME"] = self.folder.name

    def tearDown(self):
        os.environ.pop("PRO_LINKEDIN_HOME", None)
        self.folder.cleanup()

    def ask(self, title="로그인이 가끔 풀리던 버그 고침", category="retrospective", day=TODAY, **extra):
        return nudge.nudge(title, category, today=day, **extra)

    def test_asks_once_in_one_line_and_no_means_off_for_good(self):
        first = self.ask(session="s1")
        self.assertEqual(first["say"], nudge.CONSENT_LINE)
        self.assertEqual(backlog.listed(limit=5), [])  # 허락을 묻는 때는 글감을 저장하지 않음
        nudge.control("off")  # 싫어요
        for offset in (1, 20):
            self.assertEqual(self.ask("일", day=TODAY + dt.timedelta(days=offset))["silent_because"], "off")  # 다시 묻지 않음

    def test_yes_to_the_question_turns_it_on_and_it_is_never_asked_twice(self):
        self.assertEqual(self.ask()["say"], nudge.CONSENT_LINE)
        nudge.control("on")
        self.assertIn("초안 써 둘까요?", self.ask("일 1", day=TODAY + dt.timedelta(days=1))["say"])

    def test_private_repository_is_not_even_asked_about(self):
        self.assertEqual(self.ask(repo="내비공개", is_private=True)["silent_because"], "repository_not_allowed")
        self.assertEqual(self.ask()["say"], nudge.CONSENT_LINE)

    def test_one_short_line_when_on(self):
        nudge.control("on")
        result = self.ask()
        self.assertIn("초안 써 둘까요?", result["say"])
        self.assertIn(nudge.ANSWERS, result["say"])
        self.assertLess(len(result["say"]), 100)  # 짧게
        self.assertEqual(backlog.load("backlog", {})[result["id"]]["status"], "idea")  # 나중에를 받을 자리

    def test_once_per_session_once_a_day_three_a_week(self):
        nudge.control("on")
        self.assertIsNotNone(self.ask("일 1", session="s1")["say"])
        self.assertEqual(self.ask("일 2", session="s1")["silent_because"], "already_once_this_session")
        self.assertEqual(self.ask("일 3", session="s2")["silent_because"], "already_today")
        for offset, title in ((1, "일 4"), (2, "일 5")):
            self.assertIsNotNone(self.ask(title, day=TODAY + dt.timedelta(days=offset))["say"])
        self.assertEqual(self.ask("일 6", day=TODAY + dt.timedelta(days=3))["silent_because"], "week_limit")
        self.assertIsNotNone(self.ask("일 7", day=TODAY + dt.timedelta(days=8))["say"])

    def test_silent_after_a_post_and_never_the_same_occasion_twice(self):
        nudge.control("on")
        backlog.add([{"source": "told", "title": "올린 글", "date": "", "detail": {}}])
        posted_id = backlog.listed(limit=5)[0]["id"]
        backlog.change(posted_id, status="posted")
        self.assertEqual(self.ask(day=dt.date.today())["silent_because"], "posted_recently")
        self.assertIsNotNone(self.ask(day=dt.date.today() + dt.timedelta(days=3))["say"])
        self.assertEqual(self.ask(day=dt.date.today() + dt.timedelta(days=10))["silent_because"], "same_occasion_before")

    def test_not_this_kind_mutes_only_that_kind(self):
        nudge.control("on")
        nudge.control("mute", category="retrospective")
        self.assertEqual(self.ask()["silent_because"], "kind_muted")
        self.assertIsNotNone(self.ask("서비스 v2 출시", "promotion")["say"])

    def test_company_and_private_repositories_need_a_yes_for_that_repository(self):
        nudge.control("on")
        backlog.save("writing_options", {"company_folders": ["회사앱"]})
        self.assertEqual(self.ask(repo="회사앱")["silent_because"], "repository_not_allowed")
        self.assertEqual(self.ask("다른 일", repo="내비공개", is_private=True)["silent_because"], "repository_not_allowed")
        nudge.control("allow", repo="내비공개")
        said = self.ask("내비공개 v2 출시", "promotion", repo="내비공개", is_private=True)["say"]
        self.assertNotIn("내비공개", said)  # 저장소 이름은 말에 쓰지 않음
        self.assertIn("이 프로젝트", said)
        nudge.control("off")
        self.assertEqual(self.ask("또 다른 일", day=TODAY + dt.timedelta(days=20))["silent_because"], "off")


if __name__ == "__main__":
    unittest.main()

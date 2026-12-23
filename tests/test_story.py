"""story: 재료 보관, 빈 곳 질문 1개, 초안 대조 (사람과 가게는 모두 지어낸 것)"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import backlog, own_voice, store, story  # noqa: E402

TITLE = "예시 해커톤 회고록"
ITEMS = [
    {"part": "what", "text": "동네 가게의 남은 빵을 알려 주는 앱 빵지도로 본선까지 감"},
    {"part": "scene", "text": "사장님이 바쁜 시간에는 버튼 두 개를 누를 여유가 없다고 하심", "source": "notes"},
    {"part": "thought", "text": "기능이 많으면 좋은 앱인 줄 알았는데 생각이 바뀌었다"},
    {"part": "change", "text": "그날 화면 4개를 지웠다", "source": "git"},
    {"part": "now", "text": "가게 두 곳이 지금도 빵지도를 쓴다"}]
GOOD_TEXT = """예시 해커톤 회고록

동네 가게의 남은 빵을 알려 주는 앱 빵지도로 본선까지 갔다.

기능이 많으면 좋은 앱인 줄 알았는데, 사장님은 바쁜 시간에는 버튼 두 개를 누를 여유가 없다고 하셨고 그 말씀에 생각이 바뀌었다. 그날 화면 4개를 지웠다. (정말 많은 화면이었다)

가게 두 곳이 지금도 빵지도를 쓴다."""


class StoryTest(unittest.TestCase):
    def setUp(self):
        self.kept = {}
        patches = (mock.patch.object(backlog, "load", lambda name, default: self.kept.get(name, default)),
                   mock.patch.object(backlog, "save", lambda name, data: self.kept.update({name: data})))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def check(self, text, extra=()):
        story.add({"title": TITLE, "items": ITEMS + list(extra)})
        return story.check(TITLE, text, self.kept["stories"][TITLE])

    def test_missing_scene_is_looked_for_then_asked_once(self):
        answer = story.add({"title": TITLE, "items": ITEMS[:1]})
        self.assertEqual(answer["missing"][0], "scene")
        self.assertTrue(answer["look_first"])
        # 처음 한 번은 열린 초대, 그 다음부터 좁은 질문
        self.assertIn("순서 상관없이", answer["ask_user"])
        self.assertIn("장면 하나", story.add({"title": TITLE})["ask_user"])
        self.assertNotIn("scene", story.add({"title": TITLE, "no_answer": ["scene"]})["missing"])

    def test_skipped_posts_leave_the_learned_voice(self):
        own, by_agent = ({"activity": number, "text": "가게에 다녀왔습니다!! 정말 재미있었습니다."} for number in ("1", "2"))
        self.kept["own_voice"] = {"habits": own_voice.habits([own["text"]]), "posts": [own, by_agent], "skipped": []}
        with mock.patch("linkedin_ops.commands.read_command", lambda args: {"ok": False, "code": "offline"}):
            own_voice.learn()
            self.assertEqual(len(own_voice.shown()["own_posts"]), 2)
            own_voice.learn(skip="2")
            self.assertEqual(len(own_voice.shown()["own_posts"]), 1)
            own_voice.learn(skip="1")
        self.assertIsNone(own_voice.shown()["learned"])
        own_voice.forget()
        self.assertEqual(self.kept["own_voice"], {"skipped": ["1", "2"]})

    def test_items_add_up_and_are_not_kept_twice(self):
        story.add({"title": TITLE, "items": ITEMS})
        answer = story.add({"title": TITLE, "items": ITEMS[:2]})
        self.assertEqual((len(answer["items"]), answer["missing"], answer["ask_user"]), (5, [], None))

    def test_unknown_part_is_refused(self):
        with self.assertRaises(store.SettingError):
            story.add({"title": TITLE, "items": [{"part": "mood", "text": "x"}]})

    def test_text_from_the_material_passes(self):
        answer = self.check(GOOD_TEXT)
        self.assertEqual((answer["problems"], answer["not_in_text"], answer["paragraphs_without_source"]), ([], [], []))

    def test_left_out_thought_and_paragraph_from_nowhere_are_shown(self):
        answer = self.check(GOOD_TEXT.replace("가게 두 곳이 지금도 빵지도를 쓴다.", "협업은 언제나 어렵고 소통이 중요하다."))
        self.assertIn(ITEMS[4]["text"], answer["not_in_text"])
        self.assertEqual(len(answer["paragraphs_without_source"]), 1)

    def test_feeling_number_and_kept_out_words_are_problems(self):
        answer = self.check(GOOD_TEXT + "\n\n그 말씀이 오래 남았다. 팀은 37명, 예시상회와 함께했다.", [{"part": "keep_out", "text": "예시상회"}])
        self.assertLessEqual({"feeling_not_said", "number_not_in_facts", "kept_out"}, {problem["check"] for problem in answer["problems"]})

    def test_feeling_they_said_passes(self):
        answer = self.check(GOOD_TEXT + "\n\n그 말씀이 오래 남았다.", [{"part": "thought", "text": "그 말씀이 오래 남았다"}])
        self.assertEqual(answer["problems"], [])

    def test_long_retrospective_is_not_refused(self):
        long_text = GOOD_TEXT + "\n\n" + " ".join(["가게 두 곳이 지금도 빵지도를 쓴다."] * 70)
        self.assertNotIn("length", {problem["check"] for problem in self.check(long_text)["problems"]})

    def test_list_of_activities_is_noted(self):
        answer = self.check(GOOD_TEXT + "\n\n보고서를 제출했다. 영상을 제작했다. 시험을 진행했다.")
        self.assertTrue(any(note.startswith("activity_list") for note in answer["notes"]))

    def test_check_names_what_went_away_since_the_last_shown_text(self):
        self.check(GOOD_TEXT)
        story.keep({"title": TITLE, "text": GOOD_TEXT})
        shorter = GOOD_TEXT.replace(" 그날 화면 4개를 지웠다.", "")
        changes = story.check(TITLE, shorter, self.kept["stories"][TITLE])["since_last_shown"]
        self.assertEqual((changes["gone"], changes["new"]), (["그날 화면 4개를 지웠다."], []))
        self.assertGreater(changes["shorter_percent"], 0)

    def test_earlier_version_comes_back_word_for_word(self):
        self.check(GOOD_TEXT)
        story.keep({"title": TITLE, "text": GOOD_TEXT})
        answer = story.keep({"title": TITLE, "text": "다른 글", "is_accepted": True})
        self.assertEqual((answer["version"], answer["accepted_version"]), (2, 2))
        shown = story.command(mock.Mock(action="show", title=TITLE, version=1))
        self.assertEqual(shown["text"], GOOD_TEXT)
        self.assertEqual(story.command(mock.Mock(action="show", title=TITLE, version=0))["versions_kept"], 2)


if __name__ == "__main__":
    unittest.main()

"""글 종류 6개: 종류 판정, 글쓴이 성향, 추천 1개 + 후보 2개, 얇은 글감 질문, 광고 근거 확인(해요체·합니다체 동일)"""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import adcheck, backlog, post_kinds, sources  # noqa: E402

NO_STYLE = {"posted_total": 0, "counts": {}, "mostly": "", "has_history": False, "liked": [], "refused": []}


def row(topic_id, category, score, status="idea", **extra):
    return {"id": topic_id, "title": f"주제 {topic_id}", "category": category, "score": score, "status": status,
            "source": "github", "detail": extra.pop("detail", {}), "is_company": extra.pop("is_company", False), **extra}


class PostKinds(unittest.TestCase):
    def test_six_kinds_and_every_category_maps_to_one(self):
        self.assertEqual(set(post_kinds.kinds()), {"news", "story", "learned", "brag", "thought", "belief"})
        self.assertEqual(post_kinds.kind_of(row("a", "award", 5)), "news")
        self.assertEqual(post_kinds.kind_of(row("a", "retrospective", 5)), "story")
        self.assertEqual(post_kinds.kind_of(row("a", "retrospective", 5, detail={"solved": "쿼리 인덱스"})), "learned")
        self.assertEqual(post_kinds.kind_of(row("a", "opinion", 5)), "thought")

    def test_writer_who_only_posts_big_news_is_told_as_observation_and_offered_another_kind(self):
        posted = [row(str(n), "award", 5, status="posted") for n in range(4)]
        writer = post_kinds.writer_type(posted, [])
        self.assertEqual(writer["mostly"], "news")
        result = post_kinds.recommend(posted + [row("x", "promotion", 6, detail={"release": "v1.0"})], writer)
        self.assertTrue(result["first"]["is_same_kind_as_usual"])
        self.assertEqual(result["sample_kinds"], ["news", "story"])

    def test_writer_with_no_posts_gets_two_samples_and_no_style_claim(self):
        writer = post_kinds.writer_type([], [])
        self.assertEqual(writer["mostly"], "")
        self.assertEqual(post_kinds.recommend([row("x", "retrospective", 6)], writer)["sample_kinds"], ["story", "learned"])

    def test_chosen_sample_is_remembered_and_refused_kind_is_not_recommended(self):
        memories = [{"tags": ["liked-kind:story"]}, {"tags": ["refused-kind:news"]}]
        writer = post_kinds.writer_type([], memories)
        result = post_kinds.recommend([row("a", "promotion", 9), row("b", "review", 6), row("c", "retrospective", 5)], writer)
        self.assertEqual(result["first"]["kind"], "story")
        self.assertNotIn("a", {result["first"]["id"], *[o["id"] for o in result["others"]]})
        self.assertIsNone(result["sample_kinds"])

    def test_at_most_two_other_choices_and_company_work_is_not_recommended(self):
        rows = [row(str(n), "retrospective", 9 - n) for n in range(5)] + [row("co", "promotion", 20, is_company=True)]
        result = post_kinds.recommend(rows, NO_STYLE)
        self.assertEqual(len(result["others"]), 2)
        self.assertEqual([s["id"] for s in result["skip"]], ["co"])
        self.assertNotEqual(result["first"]["id"], "co")

    def test_thin_post_gets_one_question_from_found_facts_else_later(self):
        asked = post_kinds.thin_post_help(row("a", "promotion", 2, detail={"project": "예시앱", "release": "v1.2"}))
        self.assertIn("v1.2", asked["question"])
        self.assertFalse(asked["offer_later"])
        later = post_kinds.thin_post_help(row("b", "promotion", 1))
        self.assertIsNone(later["question"])
        self.assertTrue(later["offer_later"])
        self.assertIsNone(post_kinds.thin_post_help(row("c", "promotion", 9)))

    def test_topic_saved_for_later_is_not_recommended_and_kind_has_a_spoken_phrase(self):
        result = post_kinds.recommend([row("a", "retrospective", 9, status="later"), row("b", "review", 5)], NO_STYLE)
        self.assertEqual(result["first"]["id"], "b")
        from linkedin_ops import backlog
        self.assertIn("later", backlog.STATUSES)
        self.assertTrue(all(data["say"]["ko"] for data in post_kinds.kinds().values()))


class LaterKeepsComingBack(unittest.TestCase):
    """미뤄 둔 글감은 사라지지 않음: 새 사실이 생기거나 14일 뒤 돌아오고, 한 번에 1개, '다시 제안 금지'(skipped)는 따로"""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        os.environ["PRO_LINKEDIN_HOME"] = self.folder.name
        self.today = dt.date.today()

    def tearDown(self):
        os.environ.pop("PRO_LINKEDIN_HOME", None)
        self.folder.cleanup()

    def put_off(self, title, **detail):
        backlog.add([sources.topic("told", title, "", **detail)])
        topic_id = backlog.listed(limit=100)[0]["id"] if len(backlog.listed(limit=100)) == 1 else next(
            r["id"] for r in backlog.listed(limit=100) if r["title"] == title)
        backlog.change(topic_id, status="later", later_reason="아직 출시 전이에요", later_missing="출시 여부")
        return topic_id

    def test_later_item_is_kept_visible_and_not_the_first_recommendation(self):
        topic_id = self.put_off("로그인 버그 고침")
        rows = backlog.listed(limit=100)
        result = post_kinds.recommend(rows, NO_STYLE)
        self.assertIsNone(result["first"])
        self.assertIsNone(result["later_item"])  # 막 미룬 것은 바로 돌아오지 않음
        listed = post_kinds.later_items(rows)
        self.assertEqual([(i["id"], i["reason"], i["missing"]) for i in listed], [(topic_id, "아직 출시 전이에요", "출시 여부")])

    def test_comes_back_when_new_facts_turn_up(self):
        topic_id = self.put_off("로그인 버그 고침")
        backlog.add([sources.topic("told", "로그인 버그 고침", "", release="v1.3")])  # 같은 글감에 출시 사실이 생김
        row = backlog.load("backlog", {})[topic_id]
        self.assertEqual((row["status"], row["later_new_facts"]), ("later", ["release"]))
        later = post_kinds.recommend(backlog.listed(limit=100), NO_STYLE)["later_item"]
        self.assertEqual((later["id"], later["why_back"], later["missing"]), (topic_id, "new_facts", "출시 여부"))

    def test_comes_back_after_14_days_and_only_one_per_call(self):
        first_id = self.put_off("로그인 버그 고침")
        second_id = self.put_off("목록 느림 고침")
        rows = backlog.listed(limit=100)
        self.assertIsNone(post_kinds.recommend(rows, NO_STYLE, self.today + dt.timedelta(days=13))["later_item"])
        later = post_kinds.recommend(rows, NO_STYLE, self.today + dt.timedelta(days=14))["later_item"]
        self.assertIn(later["id"], {first_id, second_id})
        self.assertEqual(later["why_back"], "waited_long_enough")
        self.assertEqual(len(post_kinds.later_items(rows)), 2)  # 목록에는 둘 다

    def test_asking_to_put_off_again_restarts_the_14_days_and_skipped_never_returns(self):
        topic_id = self.put_off("로그인 버그 고침")
        backlog.change(topic_id, status="later")  # 다시 나중에: 날짜 새로 시작
        in_14 = self.today + dt.timedelta(days=14)
        self.assertEqual(post_kinds.recommend(backlog.listed(limit=100), NO_STYLE, in_14)["later_item"]["id"], topic_id)
        backlog.change(topic_id, status="skipped")  # 다시 제안 금지는 따로 고르는 선택
        rows = backlog.listed(limit=100)
        self.assertIsNone(post_kinds.recommend(rows, NO_STYLE, self.today + dt.timedelta(days=60))["later_item"])
        self.assertEqual(post_kinds.later_items(rows), [])
        self.assertNotIn("later_since", backlog.load("backlog", {})[topic_id])


class CheckableProof(unittest.TestCase):
    def test_polite_and_casual_endings_give_the_same_answer(self):
        rules = adcheck.load_rules()
        pairs = [("목록 조회 시간을 1.8초에서 0.2초로 단축했습니다.", "1.8초 걸리던 목록 조회가 이제 0.2초예요."),
                 ("처리 시간을 40% 줄였습니다.", "처리 시간을 40% 줄였어요."),
                 ("사용자가 많아졌습니다.", "사용자가 많아졌어요.")]
        for polite, casual in pairs:
            self.assertEqual(adcheck.has_checkable_proof(polite, rules), adcheck.has_checkable_proof(casual, rules), (polite, casual))


if __name__ == "__main__":
    unittest.main()

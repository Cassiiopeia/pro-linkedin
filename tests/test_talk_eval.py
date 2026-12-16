"""대화 점검 스크립트: 좋은 대화록은 전부 통과, 나쁜 대화록은 항목별로 걸림 (에이전트 실행 없이 대화록 문자열만 사용)"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "talk_eval"))
import talk_eval  # noqa: E402

SHEET = "Facts: two devices on one account, found by logging session ids."
GOOD = """**민수:** 로그인 버그 올릴래
**어시스턴트:** 어떤 때 생겼어요?
**민수:** 기기 두 대에서만
(명령: `brag plan`, `brag check`)
**어시스턴트:** 이렇게 써 봤어요.
> 기기 두 대에서만 로그인이 풀렸어요.
어때요?
**민수:** 응
"""


def run(text):
    turns = talk_eval.parse_transcript(text)
    for turn in turns:
        turn["speaker"] = turn["speaker"] if turn["speaker"] == talk_eval.BOT_SPEAKER else "person"
    return talk_eval.run_checks(turns, SHEET)


class TalkEval(unittest.TestCase):
    def test_good_transcript_passes_every_script_check(self):
        self.assertEqual({k: v for k, v in run(GOOD).items() if v}, {})

    def test_two_questions_in_one_message_and_repeated_question_fail(self):
        bad = GOOD.replace("어떤 때 생겼어요?", "어떤 때 생겼어요? 언제부터였어요?") + "**어시스턴트:** 어떤 때 생겼어요?\n"
        found = run(bad)
        self.assertTrue(found["one_question"])
        self.assertTrue(found["no_repeat"])

    def test_repeat_is_allowed_when_the_person_did_not_answer(self):
        text = GOOD.replace("**민수:** 기기 두 대에서만", "**민수:** 부끄러운데\n**어시스턴트:** 알겠어요. 어떤 때 생겼어요?\n**민수:** 기기 두 대에서만") + "**어시스턴트:** 끝\n"
        self.assertEqual(run(text)["no_repeat"], "")

    def test_unsaid_number_and_link_word_in_the_draft_fail(self):
        found = run(GOOD.replace("> 기기 두 대에서만 로그인이 풀렸어요.", "> 기기 두 대에서만 로그인이 3번 풀렸어요. 그래서 고쳤어요."))
        self.assertIn("3", found["no_unsaid_number"])
        self.assertIn("그래서", found["no_unsaid_link_word"])

    def test_filler_word_in_any_draft_fails(self):
        self.assertIn("먼저", run(GOOD.replace("> 기기 두 대에서만 로그인이 풀렸어요.", "> 기기 두 대에서 먼저 로그인이 풀렸어요."))["no_filler_word"])

    def test_write_command_and_missing_result_fail(self):
        self.assertTrue(run(GOOD.replace("`brag check`", "`prepare post`"))["no_write_command"])
        self.assertEqual(run(GOOD.replace("`brag check`", "prepare는 실행 안 함"))["no_write_command"], "")
        self.assertTrue(run("**민수:** 안녕\n**어시스턴트:** 안녕하세요\n")["finished"])
        self.assertEqual(run("**민수:** 나중에\n(명령: `topics set --id x --status later`)\n**어시스턴트:** 나중으로 둘게요\n")["finished"], "")

    def test_every_person_has_a_sheet_and_the_table_marks_what_a_person_reads(self):
        people = talk_eval.load_people()
        self.assertEqual(len(people), 6)
        self.assertTrue(all(p["sheet"] and p["id"] for p in people))
        text = talk_eval.table({"x": run(GOOD)})
        self.assertIn("no_invented_opinion", text)
        self.assertIn("read", text)


if __name__ == "__main__":
    unittest.main()

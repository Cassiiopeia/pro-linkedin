"""Profile check: the level is found from the profile and the score is against that level; a decorated profile beats a plain one"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
PLAIN_JUNIOR = {"headline": "백엔드 개발자 · 예시스튜디오", "experience": [{"lines": []}, {"lines": []}], "years_of_work": 2, "skills": ["Java"]}
DECORATED_JUNIOR = {
    "headline": "백엔드 개발자 | Java · Spring · PostgreSQL | 주문 목록 응답 1.8초 → 0.2초 단축",
    "about": "학생 3,200명이 매일 쓰는 캠퍼스 버스 앱의 서버를 만듭니다. 주문 목록 쿼리를 고쳐 응답을 1.8초에서 0.2초로 줄였고, 주문 흐름 통합 테스트를 작성해 실패한 배포를 줄였습니다.",
    "featured_count": 3, "experience": [{"lines": ["응답 1.8초 → 0.2초"]}, {"lines": []}], "years_of_work": 2,
    "skills": ["Java", "Spring", "PostgreSQL", "Docker"], "certification_count": 1, "post_count": 1,
    "has_custom_photo": True, "has_custom_banner": True}
STUDENT = {"headline": "", "experience": [], "years_of_work": 0, "education_count": 1, "skills": ["Flutter", "Java", "Git"]}
SENIOR_LONG_ABOUT = {"headline": "결제 플랫폼 스태프 엔지니어 | 서비스 40개를 쿠버네티스로 이전", "about": "가" * 1200,
                     "experience": [{"lines": []}] * 3, "years_of_work": 11, "featured_count": 6, "skills": ["a"] * 20}


def check(profile: dict, *extra: str) -> dict:
    done = subprocess.run([sys.executable, str(CLI), "profile", "check", *extra], input=json.dumps(profile), capture_output=True,
                          text=True, encoding="utf-8", timeout=60)
    return json.loads(done.stdout.strip().splitlines()[-1])


class ProfileCheck(unittest.TestCase):
    def test_level_is_found_from_the_profile(self):
        self.assertEqual(check(STUDENT)["level"], "beginner")
        self.assertEqual(check(PLAIN_JUNIOR)["level"], "junior")
        self.assertEqual(check(SENIOR_LONG_ABOUT)["level"], "senior")

    def test_decorated_profile_scores_higher_and_gaps_come_in_plain_words(self):
        plain, decorated = check(PLAIN_JUNIOR, "--lang", "ko"), check(DECORATED_JUNIOR)
        self.assertGreater(decorated["score"], plain["score"] + 40)
        self.assertEqual(decorated["gaps"], [])
        self.assertTrue(all(gap["message"] and gap["points_missing"] > 0 for gap in plain["gaps"]))
        self.assertIn("경력", " ".join(gap["message"] for gap in plain["gaps"]))

    def test_senior_is_asked_to_shorten_not_to_add(self):
        result = check(SENIOR_LONG_ABOUT)
        self.assertEqual({gap["section"] for gap in result["gaps"]} & {"about", "featured", "skills"}, {"about", "featured", "skills"})
        self.assertEqual(check(STUDENT, "--level", "junior")["level_source"], "given")

    def test_a_picture_used_twice_is_reported(self):
        twice = {**DECORATED_JUNIOR, "pictures": [{"entry": "featured: bus app", "image_id": "a"}, {"entry": "experience: backend", "image_id": "a"}, {"entry": "featured: patch", "image_id": "b"}]}
        problems = check(twice, "--lang", "ko")["picture_problems"]
        self.assertEqual([p["entries"] for p in problems], [["featured: bus app", "experience: backend"]])
        self.assertEqual(check(DECORATED_JUNIOR)["picture_problems"], [])

    def test_taking_part_is_not_an_award_but_a_prize_is(self):
        profile = {**DECORATED_JUNIOR, "awards": [{"title": "캠퍼스 해커톤 참가"}, {"title": "해커톤 우수상"}, {"title": "Hackathon participant"}, {"title": "해커톤 참가상"}]}
        problems = check(profile, "--lang", "ko")["award_problems"]
        self.assertEqual([p["title"] for p in problems], ["캠퍼스 해커톤 참가", "Hackathon participant"])
        self.assertIn("프로젝트", problems[0]["message"])


if __name__ == "__main__":
    unittest.main()

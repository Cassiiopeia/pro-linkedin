"""recommend on two made-up people: an empty student and a full but old senior; unread sections and timeouts"""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
sys.path.insert(0, str(CLI.parent))
from linkedin_ops import links_check, projects_shots, recommend_items, recommend_talk  # noqa: E402


class Site(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/slow":
            time.sleep(2)
        self.send_response(404 if self.path == "/gone" else 200)
        self.end_headers()
        self.wfile.write(b"<title>Made-up app</title>")


def project(name, **more):
    return {"name": name, "full_name": f"made-up-maker-0000/{name}", "url": f"https://example.invalid/{name}", "needs_ok": False, "own_share": 0.9,
            "awards": [], "links": [], "readme_title": "Campus bus times", "readme_summary": "An app that shows when the campus bus arrives.", **more}


def facts(base):
    return {"user": "made-up-maker-0000", "skills": {"suggested": [{"skill": "Flutter", "projects": ["made-up-maker-0000/campus-bus"], "last_used": "2026-11-01"}], "weak": []},
            "ranked": [project("campus-bus", links=[{"url": f"{base}/app", "is_live": True}]), project("notes"), project("tiny", own_share=0.05),
                       project("secret", needs_ok=True)]}


STUDENT = {"account": "made-up-student", "not_read": [], "snapshot": {
    "headline": "", "about": "", "education": ["Made-up University"], "contact_links": [], "skills": [], "experience": [], "projects": [], "awards": [], "featured": [], "featured_count": 0}}


def senior(base):
    return {"account": "made-up-senior", "not_read": [], "snapshot": {
        "contact_links": [], "headline": "Backend engineer | payments and settlement | 12 years",
        "about": "I build payment systems. " * 20, "skills": ["Java", "자바", "Spring Boot", "Kafka", "Redis"],
        "experience": [{"lines": ["Lead engineer", "Led the settlement team"]}] * 4, "years_of_work": 12,
        "projects": [{"name": "notes"}], "awards": [{"title": "Hackathon participation certificate"}],
        "featured": [f"Old product {base}/gone"], "featured_count": 1}}


class RecommendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    def run_cli(self, home, *args) -> dict:
        env = {**os.environ, "PRO_LINKEDIN_HOME": home, "PYTHONIOENCODING": "utf-8", "PRO_LINKEDIN_SHOTS_ALLOW_LOCAL": "1"}
        done = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, encoding="utf-8", env=env, timeout=120)
        return json.loads(done.stdout)

    def first_round(self, home, profile) -> dict:
        Path(home, "profile.json").write_text(json.dumps(profile), encoding="utf-8")
        Path(home, "facts.json").write_text(json.dumps(facts(self.base)), encoding="utf-8")
        result = self.run_cli(home, "recommend", "--input", f"{home}/profile.json", "--facts", f"{home}/facts.json", "--lang", "ko")
        return result

    def test_empty_student_gets_texts_to_write_and_only_a_yes_is_approved(self):
        with tempfile.TemporaryDirectory() as home:
            first = self.first_round(home, STUDENT)
            project_id = "project:made-up-maker-0000/campus-bus"
            self.assertEqual(first["items"], [])  # nothing is shown without its text
            self.assertEqual([item["id"] for item in first["to_write"]], ["headline", "about", project_id], first)
            self.assertIn({"fact": "school", "value": "Made-up University", "source": "profile education", "where": "school"}, first["to_write"][0]["facts"])
            self.assertTrue(all(row["source"] for item in first["to_write"] for row in item["facts"]))
            self.assertIn("notes", first["left_out"])
            decide = lambda answer, *more: self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", answer, *more)
            draft = lambda *values: self.run_cli(home, "recommend", "draft", "--id", "headline", *[a for v in values for a in ("--value", v)])
            self.assertEqual(decide("네")["code"], "needs_text")
            wished = draft("백엔드 개발로 이직하고 싶은 학생")
            self.assertEqual((wished["code"], wished["problems"][0]["check"]), ("not_natural", "wish_to_leave"))
            draft("Flutter student", "Student building a bus app")
            self.assertEqual(self.run_cli(home, "recommend", "more")["items"][0]["new"], ["Flutter student", "Student building a bus app"])
            self.assertEqual(self.run_cli(home, "recommend", "final")["items"], [])  # silence adds nothing
            self.assertEqual(decide("네")["code"], "needs_pick")
            decide("네 2")
            self.assertEqual(self.run_cli(home, "recommend", "final")["items"][0]["new"], "Student building a bus app")
            decide("고칠래", "--value", "Flutter developer in training")
            self.assertEqual(self.run_cli(home, "recommend", "final")["items"], [])  # the old yes is void
            decide("네")
            final = self.run_cli(home, "recommend", "final")
            record = json.loads(Path(final["path"]).read_text(encoding="utf-8"))
            self.assertEqual((record["items"][0]["after"], record["items"][0]["answer"]), ("Flutter developer in training", "change"))
            self.first_round(home, {**STUDENT, "account": "made-up-other"})
            self.assertEqual(self.run_cli(home, "recommend", "final")["items"], [])  # another account's yes does not carry over

    def test_no_facts_is_one_question_and_unread_contact_info_gives_no_link(self):
        bare = {**STUDENT["snapshot"], "education": []}
        del bare["contact_links"]
        found = {"user": "made-up-maker-0000", "ranked": [project("campus-bus", readme_summary="", links=[{"url": self.base + "/app", "is_live": True}])]}
        with mock.patch.object(projects_shots, "IS_LOCAL_ALLOWED", True):
            items = recommend_items.Proposals(bare, found, "ko", [], "beginner").build()
        self.assertNotIn("links", {item["section"] for item in items})
        self.assertEqual([i["id"] for i in recommend_items.Proposals(bare, {}, "ko", [], "beginner").build()], ["direction"])

    def test_two_versions_need_two_angles_and_every_number_needs_a_source(self):
        rules = recommend_items.load_rules()
        self.assertTrue(recommend_talk.are_alike("앱을 만든 컴퓨터공학과 학생 | Flutter · Java", "컴퓨터공학과 학생 | Flutter · Java | 앱 만든", rules))
        profile = {**STUDENT, "account": "made-up-worker", "sections": {"skills": "read", "projects": "not_read"}, "snapshot": {
            **STUDENT["snapshot"], "experience": [{"lines": ["Developer", "Cut booking errors from 30 a month to 0"]}]}}
        with tempfile.TemporaryDirectory() as home:
            first = self.first_round(home, profile)
            self.assertIn("못 읽은 곳: 프로젝트.", first["opening"])
            draft = lambda *values: self.run_cli(home, "recommend", "draft", "--id", "headline", *[a for v in values for a in ("--value", v)])
            self.assertEqual(draft("Flutter Java developer", "Java Flutter developer")["code"], "too_alike")
            self.assertEqual(draft("Developer with 5 releases", "Keeps meeting rooms bookable")["code"], "no_source")
            public = draft("Booking errors from 30 to 0 a month", "Keeps meeting rooms bookable")["card"]
            self.assertEqual(len(public["new"]), 2)  # already on the profile: not asked
            self.assertEqual(draft("Developer · Java", "Keeps meeting rooms bookable")["code"], "not_natural")
            self.assertEqual(draft("회의실 서버를 만들었습니다", "Keeps meeting rooms bookable")["code"], "headline_sentence")
            said = ["--said", "월 45건에서 2건으로 줄였어"]
            card = self.run_cli(home, "recommend", "draft", "--id", "headline", "--value", "예약 오류를 월 45건에서 2건으로 줄인 개발자",
                                "--value", "Keeps meeting rooms bookable", *said)["card"]
            self.assertEqual(card["why"], "'월 45건에서 2건'은 회사 밖에 밝혀도 되는 숫자인가요?")
            self.assertEqual(card["why"], "'월 45건에서 2건'은 회사 밖에 밝혀도 되는 숫자인가요?")
            self.assertEqual(card["new"], "Keeps meeting rooms bookable")  # 숫자 없는 안
            card = self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", "안 돼")["card"]
            self.assertEqual(card["new"], "Keeps meeting rooms bookable")
            self.assertEqual(self.run_cli(home, "recommend", "draft", "--id", "headline", "--value", "오류를 2건으로", "--value",
                                          "Keeps meeting rooms bookable", *said)["code"], "number_private")
            self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", "고칠래", "--value", "Meeting room developer")
            self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", "네")
            final = self.run_cli(home, "recommend", "final")
            self.assertIn("새로 > Meeting room developer", final["say"])
            self.assertNotIn("올릴까요?", final["say"])  # 실제 사이트의 헤드라인은 못 올림
            self.assertIn("아래 글을 붙여 넣어", final["say"])
            self.assertIn("이 줄의 근거: 적어 주신 글", final["say"])
            card = self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", "고칠래", "--value", "Developer · rooms")["card"]
            self.assertTrue(any("가운뎃점" in line for line in card["remarks"]))

    def test_a_skill_from_one_side_project_is_not_proposed_and_an_untitled_project_is_asked(self):
        found = {**facts(self.base), "ranked": [project("campus-bus", readme_title="", links=[])]}
        with mock.patch.object(projects_shots, "IS_LOCAL_ALLOWED", True):
            items = recommend_items.Proposals(STUDENT["snapshot"], found, "ko", [], "beginner").build()
        self.assertNotIn("skills", {item["section"] for item in items})
        asked = next(item for item in items if item["section"] == "projects")
        self.assertEqual(asked["kind"], "question")
        self.assertIn("뭐라고 부를까요", asked["why"])

    def test_each_line_names_where_it_comes_from(self):
        rules = recommend_items.load_rules()
        facts_rows = [{"fact": "company work", "value": "백엔드 개발자 / 누리소프트 / 예약 중복 오류를 줄임", "source": "profile experience", "where": "company"},
                      {"fact": "hackathon project", "value": "빈 회의실 예약 서비스", "source": "README of a/roomly", "where": "hackathon"}]
        found = recommend_talk.line_sources("누리소프트 백엔드 개발자 | 해커톤에서 빈 회의실 예약 서비스 개발", facts_rows, rules, "ko")
        self.assertEqual([where for _, where in found], ["회사", "해커톤"])

    def test_no_korean_sentence_leaves_the_particle_open(self):
        pattern = re.compile(r"(은|는|이|가|을|를|와|과)\((은|는|이|가|을|를|와|과)\)")
        for path in (CLI.parent / "linkedin_ops").glob("*.json"):
            text = path.read_text(encoding="utf-8")
            text = "\n".join(line for line in text.splitlines() if '"_note"' not in line)
            self.assertIsNone(pattern.search(text), path.name)

    def test_remove_items_take_the_word_as_removal(self):
        rules = recommend_items.load_rules()
        for kind, typed, expected in (("remove", "빼", ("yes", None)), ("remove", "그대로", ("no", None)), ("text", "안 할래", ("no", None)),
                                      ("text", "빼", (None, None)), ("text", "네 2번", ("yes", 2)), ("award", "내가 받았어", ("yes", None)),
                                      ("award", "내 것 아니야", ("no", None)), ("award", "네", (None, None))):
            self.assertEqual(recommend_talk.read_answer({"kind": kind}, typed, rules), expected, typed)

    def test_full_old_senior_gets_errors_first(self):
        with tempfile.TemporaryDirectory() as home:
            first = self.first_round(home, senior(self.base))
            self.assertEqual([item["id"].split(":")[0] for item in first["items"]], ["dead", "double"], first)
            self.assertEqual([item["id"].split(":")[0] for item in first["to_write"]], ["project"], first)  # its text comes first

    def test_an_unread_section_is_never_judged_and_nothing_left_is_said(self):
        items = recommend_items.Proposals(STUDENT["snapshot"], {"user": "made-up-maker-0000", "ranked": [], "skills": facts(self.base)["skills"]}, "en",
                                          ["skills", "featured", "projects"], "beginner").build()
        self.assertFalse({item["section"] for item in items} & {"skills", "featured", "projects"}, items)
        full = {**senior(self.base)["snapshot"], "skills": ["Java"], "awards": [], "featured": [], "experience": [],
                "about": "I cut settlement time by 40 percent. " * 15}
        self.assertEqual(recommend_items.Proposals(full, {}, "en", ["featured"], "senior").build(), [])

    def test_a_timeout_is_unknown_not_dead(self):
        with mock.patch.object(projects_shots, "IS_LOCAL_ALLOWED", True), mock.patch.object(projects_shots, "REQUEST_TIMEOUT_SECONDS", 0.5):
            self.assertEqual(links_check.check(self.base + "/slow")["state"], "unknown")
            self.assertEqual(links_check.check(self.base + "/gone")["state"], "dead")
        self.assertEqual(links_check.check("https://bit.ly/abc")["state"], "refused")
        self.assertEqual(links_check.without_tracking("https://example.com/a?utm_source=x&id=1"), "https://example.com/a?id=1")


if __name__ == "__main__":
    unittest.main()

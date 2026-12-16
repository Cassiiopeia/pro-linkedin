"""recommend on two made-up people: an empty student and a full but old senior; unread sections and timeouts"""
import json
import os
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
from linkedin_ops import links_check, projects_shots, recommend_items  # noqa: E402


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
            "awards": [], "links": [], **more}


def facts(base):
    return {"user": "made-up-maker-0000", "skills": {"suggested": [{"skill": "Flutter", "projects": ["made-up-maker-0000/notes"], "last_used": "2026-11-01"}], "weak": []},
            "ranked": [project("notes", links=[{"url": f"{base}/app", "is_live": True}]), project("tiny", own_share=0.05),
                       project("secret", needs_ok=True)]}


STUDENT = {"account": "made-up-student", "not_read": [], "snapshot": {
    "headline": "", "about": "", "skills": [], "experience": [], "projects": [], "awards": [], "featured": [], "featured_count": 0}}


def senior(base):
    return {"account": "made-up-senior", "not_read": [], "snapshot": {
        "headline": "Backend engineer | payments and settlement | 12 years",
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
        folder = os.environ.get("RECOMMEND_EXAMPLES")  # 증거용 출력 파일
        if folder and not Path(folder, f"{profile['account']}.json").exists():  # 첫 제안만 남김
            Path(folder, f"{profile['account']}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        return result

    def test_empty_student_gets_three_and_only_a_yes_is_approved(self):
        with tempfile.TemporaryDirectory() as home:
            first = self.first_round(home, STUDENT)
            self.assertEqual([item["id"] for item in first["items"]], ["headline", "about", "project:made-up-maker-0000/notes"], first)
            self.assertEqual(self.run_cli(home, "recommend", "final")["items"], [])  # silence adds nothing
            self.assertEqual(self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", "yes")["code"], "needs_text")
            self.run_cli(home, "recommend", "draft", "--id", "headline", "--value", "Flutter student")
            self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", "yes")
            self.assertEqual(len(self.run_cli(home, "recommend", "final")["items"]), 1)
            self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", "change", "--value", "Flutter developer in training")
            self.assertEqual(self.run_cli(home, "recommend", "final")["items"], [])  # the old yes is void
            self.run_cli(home, "recommend", "decide", "--id", "headline", "--answer", "yes")
            final = self.run_cli(home, "recommend", "final")
            record = json.loads(Path(final["path"]).read_text(encoding="utf-8"))
            self.assertEqual((record["items"][0]["after"], record["items"][0]["answer"]), ("Flutter developer in training", "change"))
            self.first_round(home, {**STUDENT, "account": "made-up-other"})
            self.assertEqual(self.run_cli(home, "recommend", "final")["items"], [])  # another account's yes does not carry over
            self.first_round(home, STUDENT)
            ids = [item["id"] for item in self.run_cli(home, "recommend", "more")["items"]]
            self.assertNotIn("headline", ids)
            self.assertNotIn("tiny", json.dumps(ids))
            self.assertNotIn("secret", json.dumps(ids))

    def test_full_old_senior_gets_errors_first(self):
        with tempfile.TemporaryDirectory() as home:
            first = self.first_round(home, senior(self.base))
            self.assertEqual([item["id"].split(":")[0] for item in first["items"]], ["dead", "double", "links"], first)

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

"""next: one item at a time, found first, remembered answers, private projects never offered"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
FACTS = {"skills": {"suggested": [{"skill": "Spring Boot", "projects": ["maker/api", "maker/shop"], "last_used": "2026-12-01", "own_commits": 90},
                                  {"skill": "Flutter", "projects": ["maker/app"], "last_used": "2026-11-01", "own_commits": 40}],
                    "weak": ["Scratch"]},
         "ranked": [{"name": "secret", "needs_ok": True, "reasons": ["x"], "links": [], "url": "https://example.com/s", "awards": []},
                    {"name": "shop", "needs_ok": False, "reasons": ["has tests"], "url": "https://example.com/shop",
                     "links": [{"url": "https://example.com/live", "is_live": True}], "awards": ["Winner of the club contest"]}]}
EMPTY = {"headline": "", "about": "", "experience": [], "skills": [], "featured_count": 0, "education_count": 0}


class NextGapTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.folder = Path(self.home.name)
        (self.folder / "facts.json").write_text(json.dumps(FACTS), encoding="utf-8")

    def run_cli(self, *args, profile=None) -> dict:
        done = subprocess.run([sys.executable, str(CLI), "next", *args], input=json.dumps(profile or EMPTY), capture_output=True,
                              text=True, encoding="utf-8", env={**os.environ, "PRO_LINKEDIN_HOME": self.home.name}, timeout=60)
        return json.loads(done.stdout)

    def walk(self, answer: str, profile=None) -> list[dict]:
        seen = []
        while True:
            item = self.run_cli("--facts", str(self.folder / "facts.json"), profile=profile)["item"]
            if not item:
                return seen
            seen.append(item)
            self.assertLess(len(seen), 40)
            self.run_cli("--answer", answer, "--id", item["id"])

    def test_one_item_with_why_found_and_gain(self):
        result = self.run_cli("--facts", str(self.folder / "facts.json"))
        item = result["item"]
        self.assertGreater(item["score_after"], result["score_now"])
        self.assertTrue(item["why"] and item["question"])

    def test_skip_is_never_asked_twice_and_ends(self):
        seen = self.walk("skip")
        ids = [item["id"] for item in seen]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("skill:spring boot", ids)
        self.assertIn("award:shop", ids)
        self.assertNotIn("secret", json.dumps(seen))
        self.assertLess(ids.index("skill:spring boot"), ids.index("skill:flutter"))
        self.assertIsNone(self.run_cli("--facts", str(self.folder / "facts.json"))["item"])

    def test_questions_without_facts_carry_an_example(self):
        item = next(i for i in self.walk_without_facts() if i["section"] == "about")
        self.assertTrue(item["example"])

    def walk_without_facts(self):
        while True:
            item = self.run_cli()["item"]
            if not item:
                return
            yield item
            self.run_cli("--answer", "none", "--id", item["id"])

    def test_doubled_and_weak_skills_are_offered_for_removal(self):
        profile = {**EMPTY, "skills": ["Spring Boot", "스프링 프레임워크", "Scratch"]}
        ids = [item["id"] for item in self.walk("skip", profile)]
        self.assertIn("remove-skill:스프링 프레임워크", ids)
        self.assertIn("remove-skill:scratch", ids)
        self.assertNotIn("skill:spring boot", ids)


if __name__ == "__main__":
    unittest.main()

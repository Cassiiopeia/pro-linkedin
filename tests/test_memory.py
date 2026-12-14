"""Writing memory: learn, recall, forget and tidy keep lessons on this computer; no browser and no site"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


class WritingMemory(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.env = {**os.environ, "PRO_LINKEDIN_HOME": str(self.home), "PYTHONIOENCODING": "utf-8"}

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def call(self, *args, stdin=None):
        done = subprocess.run([sys.executable, str(CLI), *args], input=stdin, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=self.env, timeout=60)
        self.assertTrue(done.stdout.strip(), done.stderr[-500:])
        return json.loads(done.stdout.strip().splitlines()[-1])

    def saved(self):
        return json.loads((self.home / "work" / "memory.json").read_text(encoding="utf-8"))

    def test_learn_counts_the_same_lesson_once_and_recall_filters(self):
        first = self.call("memory", "learn", "--text", "Start with the result, not the plan", "--tags", "career")
        again = self.call("memory", "learn", "--text", "start with  the result, not the plan", "--tags", "Milestone")
        self.assertTrue(first["is_new"])
        self.assertEqual((again["is_new"], again["entry"]["id"], again["entry"]["count"]),
                         (False, first["entry"]["id"], 2))
        self.assertEqual(again["entry"]["tags"], ["career", "milestone"])
        edit = self.call("memory", "learn", "--kind", "edit", "--text", "Name what broke",
                         "--before", "We hit an issue", "--after", "The nightly build broke")
        self.assertEqual(edit["entry"]["after"], "The nightly build broke")
        told = self.call("memory", "learn", "--input", "-",
                         stdin=json.dumps({"text": "짧은 첫 문장", "tags": ["opinion"], "kind": "preference"}))
        self.assertEqual(told["total"], 3)
        career = [row["text"] for row in self.call("memory", "recall", "--tags", "career")["entries"]]
        self.assertEqual(career[0], "start with the result, not the plan")  # most confirmed first, spaces folded
        self.assertIn("Name what broke", career)  # an untagged lesson applies everywhere
        self.assertNotIn("짧은 첫 문장", career)
        found = self.call("memory", "recall", "--query", "nightly")["entries"]
        self.assertEqual([row["id"] for row in found], [edit["entry"]["id"]])
        self.assertEqual(len(self.call("check", stdin="A short draft")["learned"]), 3)

    def test_refusals_and_forget(self):
        self.assertEqual(self.call("memory", "learn")["code"], "bad_input")
        self.assertEqual(self.call("memory", "learn", "--text", "x" * 301)["code"], "bad_input")
        self.assertEqual(self.call("memory", "learn", "--text", "x", "--kind", "rumour")["code"], "bad_input")
        self.assertEqual(self.call("memory", "learn", "--text", "x", "--kind", "edit")["code"], "bad_input")
        entry = self.call("memory", "learn", "--text", "No hashtags")["entry"]
        self.assertEqual(self.call("memory", "forget")["code"], "bad_input")
        self.assertEqual(self.call("memory", "forget", "--id", "missing")["code"], "bad_input")
        self.assertEqual(self.call("memory", "forget", "--id", entry["id"])["total"], 0)
        self.assertEqual(self.saved(), {})

    def test_full_memory_refuses_and_tidy_only_lists(self):
        old = {"count": 1, "created": "2020-01-01", "updated": "2020-01-01", "kind": "feedback", "tags": []}
        texts = [f"lesson number {n}" for n in range(198)]
        texts += ["lesson number one about short hooks", "lesson number one about short hooks please"]
        ids = [hashlib.sha1(text.encode("utf-8")).hexdigest()[:8] for text in texts]
        rows = {key: {**old, "id": key, "text": text} for key, text in zip(ids, texts)}
        path = self.home / "work" / "memory.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(rows), encoding="utf-8")
        full = self.call("memory", "learn", "--text", "One more")
        self.assertEqual((full["ok"], full["code"]), (False, "memory_full"), full)
        self.assertEqual(self.call("memory", "learn", "--text", "lesson number 7")["entry"]["count"], 2)  # known one
        self.assertEqual(self.call("memory", "recall", "--limit", "5")["next"], "memory tidy")
        tidy = self.call("memory", "tidy")
        self.assertEqual([pair["ids"] for pair in tidy["similar"]], [ids[-2:]])
        self.assertEqual(len(tidy["stale"]), 199)  # the one learned twice is not stale
        self.assertIn("memory forget", tidy["next"])
        self.assertEqual(len(self.saved()), 200)  # tidy removes nothing by itself


if __name__ == "__main__":
    unittest.main()

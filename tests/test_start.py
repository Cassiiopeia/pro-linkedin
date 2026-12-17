"""start: saved files only; answers are notes, not verdicts"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


def run(home, *args, stdin=None):
    env = {**os.environ, "PRO_LINKEDIN_HOME": str(home), "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run([sys.executable, str(CLI), *args], input=stdin, env=env, capture_output=True, text=True, encoding="utf-8")
    return json.loads(done.stdout.strip().splitlines()[-1])


class StartTest(unittest.TestCase):
    def test_a_second_talk_starts_from_the_saved_copy(self):
        with tempfile.TemporaryDirectory() as home:
            self.assertIsNone(run(home, "start")["profile"])
            run(home, "config", "set", "--key", "expected_account", "--value", "made-up-member")
            folder = Path(home) / "work" / "profile" / time.strftime("%Y%m%d-%H%M%S")
            folder.mkdir(parents=True)
            (folder / "profile.json").write_text(json.dumps({"account": "made-up-member", "snapshot": {"headline": "Developer", "about": ""}}), encoding="utf-8")
            done = run(home, "start")
            self.assertTrue(done["profile"]["is_from_today"], done)
            self.assertIn("recommend --input", done["next"])
            self.assertEqual(done["read"], "references/first-talk.md")

    def test_a_no_is_a_note_and_only_never_closes(self):
        with tempfile.TemporaryDirectory() as home:
            snapshot = json.dumps({"headline": "", "about": "", "skills": []})
            first = run(home, "next", stdin=snapshot)["item"]["id"]
            run(home, "next", "--answer", "skip", "--id", first, "--words", "그건 다음에")
            other = run(home, "next", stdin=snapshot)
            self.assertNotEqual(other["item"]["id"], first)
            self.assertIn(first, [row["id"] for row in run(home, "start")["put_off"]])
            self.assertEqual([(row["id"], row["words"]) for row in other["noted"]], [(first, "그건 다음에")])
            run(home, "next", "--answer", "never", "--id", first)
            self.assertNotIn("noted", run(home, "next", stdin=snapshot))
            run(home, "next", "--answer", "open", "--id", first)
            self.assertEqual(run(home, "next", stdin=snapshot)["item"]["id"], first)


if __name__ == "__main__":
    unittest.main()

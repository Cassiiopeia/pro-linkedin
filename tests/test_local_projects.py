"""local connect: only the named folder, only manifests and README, others' repositories ask first"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


class LocalConnectTest(unittest.TestCase):
    def setUp(self):
        base = tempfile.TemporaryDirectory()
        self.addCleanup(base.cleanup)
        self.home, self.work = Path(base.name) / "home", Path(base.name) / "work"
        self.home.mkdir()
        self.clone("mine", None, {"package.json": '{"dependencies": {"react": "1"}}', "README.md": "# App\nWinner of the club contest\n",
                                  ".env": "SECRET=do-not-read", "src/a.ts": "x"})
        self.clone("company", "https://github.com/some-employer/company.git", {"pom.xml": "spring-boot secret-code-name"})

    def clone(self, name: str, remote: str | None, files: dict):
        folder = self.work / name
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text, encoding="utf-8")

        def git(*args):
            subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True)

        git("init", "-q")
        git("config", "user.email", "maker@example.com")
        git("config", "user.name", "maker")
        git("config", "commit.gpgsign", "false")
        if remote:
            git("remote", "add", "origin", remote)
        for number in range(3):
            (folder / "log.txt").write_text(str(number), encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "work")

    def run_cli(self, *args) -> dict:
        done = subprocess.run([sys.executable, str(CLI), *args], input='{"skills": []}', capture_output=True, text=True,
                              encoding="utf-8", env={**os.environ, "PRO_LINKEDIN_HOME": str(self.home)}, timeout=60)
        return json.loads(done.stdout)

    def test_reads_own_work_and_asks_before_others(self):
        result = self.run_cli("local", "connect", str(self.work))
        self.assertEqual([p["name"] for p in result["projects"]], ["mine"])
        self.assertEqual(result["ask_first"], [{"name": "company", "belongs_to": "some-employer"}])
        self.assertEqual(result["read"], {"mine": ["package.json", "README.md"]})
        self.assertIn("React", result["projects"][0]["tools"])
        self.assertNotIn("do-not-read", json.dumps(result))
        self.assertEqual(self.run_cli("next")["level"], "beginner")

    def test_a_yes_includes_it_and_forget_removes(self):
        result = self.run_cli("local", "connect", str(self.work), "--include", "company")
        self.assertEqual(sorted(p["name"] for p in result["projects"]), ["company", "mine"])
        self.run_cli("local", "forget", str(self.work))
        self.assertEqual(self.run_cli("local", "list")["folders"], {})

    def test_home_folder_is_refused(self):
        self.assertEqual(self.run_cli("local", "connect", "~")["code"], "bad_folder")


if __name__ == "__main__":
    unittest.main()

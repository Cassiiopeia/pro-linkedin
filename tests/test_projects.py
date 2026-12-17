"""projects scan and rank on a fixture GitHub: 2 organizations, 60 repositories, exclusions, reasons, skills, speed"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

from free_port import free_port

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


class Projects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        port = free_port()
        cls.home = Path(tempfile.mkdtemp())
        cls.env = {key: value for key, value in os.environ.items() if key not in ("GITHUB_TOKEN", "GH_TOKEN")}
        cls.env.update(PRO_LINKEDIN_HOME=str(cls.home), PRO_LINKEDIN_GITHUB_API=f"http://127.0.0.1:{port}",
                       PRO_LINKEDIN_NO_SYSTEM_SIGNIN="1", PYTHONIOENCODING="utf-8")
        cls.server = subprocess.Popen([sys.executable, str(ROOT / "tests" / "fixture_github.py"), str(port)])
        cls.addClassCleanup(cls.server.kill)
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/site/up", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        cls.out = cls.home / "out"
        cls.scan = cls.call("projects", "scan", "--out", str(cls.out), "--user", "maker")

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()
        cls.server.wait()
        shutil.rmtree(cls.home, ignore_errors=True)

    @classmethod
    def call(cls, *args):
        done = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=cls.env, timeout=200)
        return json.loads(done.stdout.strip().splitlines()[-1])

    def data(self, name):
        return json.loads((self.out / name).read_text(encoding="utf-8"))

    def test_1_sixty_repositories_under_a_minute_with_reasons_for_what_is_left_out(self):
        self.assertTrue(self.scan["ok"], self.scan)
        self.assertLess(self.scan["seconds"], 60)
        self.assertEqual(self.scan["organizations"], ["club-one", "club-two"])
        left = {row["full_name"].split("/")[1]: row["reason"] for row in self.data("scan.json")["left_out"]}
        self.assertEqual(left["forked-thing"], "fork")
        self.assertEqual(left["nothing-inside"], "empty")
        self.assertIn("course work", left["java-homework"])
        self.assertEqual(left["not-mine"], "no commits of yours")
        self.assertIn("profile", left["maker"])
        self.assertNotIn("secret-work", json.dumps(self.data("scan.json")["projects"]))  # no token: public data only

    def test_2_rank_puts_shipped_first_and_says_why(self):
        self.call("projects", "rank", "--scan", str(self.out / "scan.json"))
        ranked = self.data("projects.json")["ranked"]
        self.assertEqual([row["name"] for row in ranked[:2]], ["shipped-app", "prize-winner"])
        self.assertIn("on a store and reachable", ranked[0]["reasons"])
        self.assertIn("an award is named in the README", ranked[1]["reasons"])
        self.assertTrue(any(p.endswith("docs/screen.png") for p in ranked[0]["pictures"]))
        self.assertFalse(any("shields" in p for p in ranked[0]["pictures"]))

    def test_3_skills_come_from_own_commits_and_manifests(self):
        skills = {row["skill"] for row in self.data("scan.json")["skills"]["suggested"]}
        self.assertTrue({"Spring Boot", "Docker", "GitHub Actions", "React", "Java", "Python"} <= skills, skills)

    def test_4_exclusion_rules_and_no_sign_in(self):
        self.call("projects", "exclude", "club-one/*")
        again = self.call("projects", "scan", "--out", str(self.out), "--user", "maker")
        self.assertNotIn("prize-winner", [row["name"] for row in self.data("scan.json")["projects"]], again)
        connect = self.call("github", "connect")
        self.assertFalse(connect["is_connected"], connect)

    def test_5_the_machines_account_is_named_with_its_source(self):
        from unittest import mock
        sys.path.insert(0, str(CLI.parent))
        from linkedin_ops import projects_commands
        told = projects_commands._whose_account("maker", "gh sign-in")
        self.assertIn("GitHub CLI", told["ask_user"]["ko"])
        self.assertIn("maker", told["ask_user"]["en"])
        self.assertIn("projects scan --user maker", told["next"])
        with mock.patch.dict(os.environ, {"PRO_LINKEDIN_HOME": tempfile.mkdtemp()}), \
                mock.patch.object(projects_commands.projects_scan, "scan", return_value={"ok": True}):
            args = mock.Mock(action="scan", user=None, out=None, clones=None, fresh=False)
            self.assertIn("projects rank --scan", projects_commands.projects_command(args)["next"])  # a folder is chosen

    def test_6_outside_work_is_found_and_the_user_can_add_more(self):
        names = [row["name"] for row in self.data("scan.json")["projects"]]
        self.assertIn("shared-tool", names)
        self.assertNotIn("told-by-user", names)
        self.assertIn("club-one", self.scan["ask_more"]["ko"])
        more = self.call("projects", "scan", "--out", str(self.home / "more"), "--user", "maker",
                         "--repo", "https://github.com/friend-team/told-by-user", "--repo", "nobody/nothing")
        self.assertIn("told-by-user", (self.home / "more" / "scan.json").read_text(encoding="utf-8"))
        self.assertEqual(more["not_found"], ["nobody/nothing"])
        unknown = self.call("projects", "scan", "--out", str(self.home / "none"))
        self.assertEqual(unknown["code"], "github_user_needed")
        self.assertIn("GitHub", unknown["ask_user"]["ko"])

    def test_7_another_account_is_not_read_through_the_signed_in_one(self):
        from unittest import mock
        sys.path.insert(0, str(CLI.parent))
        from linkedin_ops import projects_scan
        client = mock.Mock(token="t")
        client.get.side_effect = lambda path: {"login": "signed-in"} if path == "/user" else {}
        client.get_all.return_value = []
        projects_scan.list_repos(client, "someone-else")
        asked = [call.args[0] for call in client.get_all.call_args_list]
        self.assertTrue(all(path.startswith("/users/someone-else/") for path in asked), asked)


if __name__ == "__main__":
    unittest.main()

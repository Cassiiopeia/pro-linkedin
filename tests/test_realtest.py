"""Real-account test mode against the fixture site: baseline, guarded test post, delete by exact id, comparison"""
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

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
from free_port import free_port

PORT = free_port()
BASE = f"http://127.0.0.1:{PORT}"
TEST_TEXT = "pro-linkedin test hello"


class RealTestMode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = Path(tempfile.mkdtemp())
        cls.env = {**os.environ, "PRO_LINKEDIN_HOME": str(cls.home), "PRO_LINKEDIN_BASE_URL": BASE,
                   "PYTHONIOENCODING": "utf-8"}
        cls.server = subprocess.Popen([sys.executable, str(ROOT / "tests" / "fixture_site.py"), str(PORT)])
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/__state", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        cls.call("config", "set", "--key", "headed", "--value", "off")
        cls.call("config", "set", "--key", "expected_account", "--value", "fixture-member")

    @classmethod
    def tearDownClass(cls):
        cls.call("close")
        cls.server.terminate()
        cls.server.wait()
        shutil.rmtree(cls.home, ignore_errors=True)

    @classmethod
    def call(cls, *args, stdin=None):
        done = subprocess.run([sys.executable, str(CLI), *args], input=stdin, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=cls.env, timeout=300)
        if not done.stdout.strip():
            raise AssertionError(f"no output from {args[:2]}: {done.stderr.strip()[-600:]}")
        return json.loads(done.stdout.strip().splitlines()[-1])

    def prepare(self, action, fields):
        return self.call("prepare", action, "--input", "-", stdin=json.dumps(fields))

    def publish(self, action, fields):
        draft = self.prepare(action, fields)
        self.assertTrue(draft["ok"], draft)
        filled = self.call("fill", draft["draft"])
        self.assertTrue(filled["ok"], filled)
        return self.call("submit", draft["draft"], "--confirm", filled["confirm_code"])

    def reset(self):
        """Each test starts without the records of the one before"""
        shutil.rmtree(self.home / "work" / "realtest", ignore_errors=True)

    def mode(self, *names):
        urllib.request.urlopen(f"{BASE}/__mode?" + "&".join(names)).read()

    def test_1_guarded_test_post_is_deleted_by_id_and_everything_is_identical(self):
        self.mode()
        started = self.call("realtest", "start")
        self.assertTrue(started["ok"], started)
        # the oldest post needs scrolling and "Show more"; Honors loads only on scroll; Analytics is not compared
        self.assertEqual((started["posts"], started["sections"]), (2, 5), started)
        self.assertEqual(started["composer"], {"visibility": "anyone", "comments": "anyone"})
        for action, fields in (("award-add", {"title": "x", "issuer": "y", "month": 1, "year": 2026}),
                               ("photo", {"image": "x.png"}),
                               ("post", {"text": TEST_TEXT, "comments": "anyone"}),
                               ("post", {"text": TEST_TEXT, "visibility": "anyone"}),
                               ("post", {"text": "no prefix"}),
                               ("post", {"text": TEST_TEXT + " @someone"})):
            with self.subTest(action=action, fields=fields):
                self.assertIn(self.prepare(action, fields).get("code"), ("realtest_refused", "bad_input"))
        self.assertEqual(self.publish("post", {"text": TEST_TEXT})["code"], "ok")
        created = self.call("realtest", "status")["created"]
        self.assertEqual(len(created), 1, created)
        self.assertEqual(self.prepare("post", {"text": TEST_TEXT + " again"})["code"], "realtest_refused")  # one at a time
        self.assertEqual(self.prepare("post-delete", {"activity": "999999", "quote": "older"})["code"], "realtest_refused")
        self.assertEqual(self.prepare("post-delete", {"activity": created[0], "quote": "another text"})["code"],
                         "realtest_refused")
        self.assertEqual(self.publish("post-delete", {"activity": created[0], "quote": TEST_TEXT})["code"], "ok")
        self.mode("counters_moved")  # numbers of viewers and followers move by themselves
        finished = self.call("realtest", "finish")  # the composer remembers connections: it is put back to anyone
        self.assertTrue(finished["identical"], finished)
        self.assertEqual(self.call("prepare", "award-add", "--input", "-",
                                   stdin=json.dumps({"title": "x", "issuer": "y", "month": 1, "year": 2026}))["ok"], True)

    def test_2_a_difference_blocks_all_further_work(self):
        self.mode()
        self.assertTrue(self.call("realtest", "start")["ok"])
        self.assertEqual(self.publish("post", {"text": TEST_TEXT + " left behind"})["code"], "ok")  # never deleted
        self.mode("profile_changed")
        finished = self.call("realtest", "finish")
        self.assertEqual(finished["code"], "baseline_differs", finished)
        rows = " | ".join(finished["differences"])
        self.assertIn("still exists", rows)
        self.assertIn("sections: About changed", rows)
        self.assertNotIn("composer", rows)  # the audience was put back even though the comparison failed
        self.assertEqual(self.prepare("post", {"text": TEST_TEXT + " more"})["code"], "realtest_blocked")
        self.assertEqual(self.call("realtest", "start")["code"], "realtest_active")
        self.mode()
        left = self.call("realtest", "status")["created"][-1]  # blocked, but the test's own post can still go
        self.assertEqual(self.publish("post-delete", {"activity": left, "quote": TEST_TEXT})["code"], "ok")

    def test_2b_only_a_text_and_image_named_at_start_may_leave_the_test_prefix(self):
        self.reset()
        chosen = Path(self.home) / "chosen.txt"
        chosen.write_text("An owner chosen text\n\nwith a second paragraph", encoding="utf-8")
        named_image, other_image = Path(self.home) / "named.png", Path(self.home) / "other.png"
        named_image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"named")
        other_image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"other")
        self.assertTrue(self.call("realtest", "start", "--allow-text", str(chosen), "--allow-image", str(named_image))["ok"])
        both = {"visibility": "connections", "comments": "connections"}
        self.assertEqual(self.prepare("post", {"text": "Another text", **both})["code"], "realtest_refused")
        self.assertEqual(self.prepare("post", {"text": chosen.read_text(encoding="utf-8"), "image": str(other_image), **both})["code"],
                         "realtest_refused")
        self.assertIn("draft", self.prepare("post", {"text": chosen.read_text(encoding="utf-8"), "image": str(named_image), **both}))

    def test_3_an_unsent_draft_stops_the_test_and_is_kept(self):
        self.reset()
        self.mode("draft")
        started = self.call("realtest", "start")
        self.assertEqual(started["code"], "leftover_text", started)
        self.mode()

    def test_4_a_post_without_proof_on_the_page_still_gets_its_id_saved(self):
        self.reset()
        self.mode("silent_post")
        self.assertTrue(self.call("realtest", "start")["ok"])
        draft = self.prepare("post", {"text": TEST_TEXT + " silent"})
        filled = self.call("fill", draft["draft"])
        sent = self.call("submit", draft["draft"], "--confirm", filled["confirm_code"])
        self.assertEqual(sent["code"], "result_unknown", sent)
        created = self.call("realtest", "status")["created"]
        self.assertEqual(len(created), 1, created)
        self.mode()
        self.assertEqual(self.publish("post-delete", {"activity": created[0], "quote": TEST_TEXT})["code"], "ok")
        finished = self.call("realtest", "finish")
        self.assertTrue(finished["identical"], finished)

    def test_5_a_change_below_the_first_screen_is_seen(self):
        self.reset()
        self.assertTrue(self.call("realtest", "start")["ok"])
        self.mode("late_changed")
        finished = self.call("realtest", "finish")
        self.assertIn("Honors", " ".join(finished.get("differences", [])), finished)
        self.mode()


if __name__ == "__main__":
    unittest.main()

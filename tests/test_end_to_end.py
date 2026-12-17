"""Every command against the local fixture site, with a throwaway home folder and a headless browser"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
from free_port import free_port

PORT = free_port()
BASE = f"http://127.0.0.1:{PORT}"
POST = "https://www.linkedin.com/feed/update/urn:li:activity:1/"


def png(path: Path) -> str:
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND", b""))
    return str(path)


class EndToEnd(unittest.TestCase):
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
        cls.image = png(cls.home / "shot.png")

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

    def fill(self, action, fields):
        draft = self.call("prepare", action, "--input", "-", stdin=json.dumps(fields))
        self.assertTrue(draft["ok"], draft)
        return draft["draft"], self.call("fill", draft["draft"])

    def publish(self, action, fields):
        draft, filled = self.fill(action, fields)
        self.assertTrue(filled["ok"], filled)
        return self.call("submit", draft, "--confirm", filled["confirm_code"])

    def state(self):
        return json.loads(urllib.request.urlopen(BASE + "/__state").read())

    def mode(self, *names):
        urllib.request.urlopen(f"{BASE}/__mode?" + "&".join(names)).read()

    def test_0_first_sign_in_and_no_repeated_notice(self):
        self.assertTrue(self.call("login", "--notice-said")["ok"])
        self.assertEqual(self.call("doctor")["settings"]["signin_method"], "not chosen")
        _, filled = self.fill("post", {"text": "first post check"})
        self.assertNotIn("terms", filled)  # 안내 문장은 첫 로그인 전 한 번뿐

    def test_1_sign_in_state(self):
        self.assertTrue(self.call("login")["ok"])
        self.assertTrue(self.call("status")["is_logged_in"])

    def test_2_publish_actions(self):
        self.mode()
        for action, fields in (
                ("post", {"text": "Hello from the fixture", "image": self.image}),
                ("comment", {"url": POST, "text": "Nice"}),
                ("reply", {"url": POST, "author": "Sam Lee", "quote": "very nice", "text": "Thanks Sam"}),
                ("award-add", {"title": "Best Paper", "issuer": "IEEE", "month": 12, "year": 2026, "image": self.image,
                               "media_title": "Certificate"}),
                ("award-edit", {"id": "100", "description": "updated"}),
                ("cert-add", {"name": "AWS SAA", "organization": "AWS", "month": 3, "year": 2026}),
                ("education-add", {"school": "Example University", "degree": "BSc", "field_of_study": "Computing",
                                   "start_month": 9, "start_year": 2018, "end_month": 6, "end_year": 2022}),
                ("education-edit", {"id": "100", "degree": "MSc"})):
            with self.subTest(action):
                result = self.publish(action, fields)
                self.assertEqual(result["code"], "ok", result)
                self.assertEqual(result.get("picture"), "seen" if "image" in fields else None, result)
        education = [entry for entry in self.state() if entry["kind"] == "education"][0]
        self.assertEqual((education["school"], education["degree"], education["field_of_study"]),
                         ("Example University", "MSc", "Computing"))  # edit changed only the degree
        self.assertEqual([entry["to"] for entry in self.state() if entry["kind"] == "reply"],
                         ["Sam Lee: Agreed, very nice"])
        # 로컬 사이트 제출은 장부에 안 남으므로, 실사이트 제출 1건이 있는 상태를 장부로 재현

    def test_3_safety(self):
        self.mode()
        _, ambiguous = self.fill("reply", {"url": POST, "author": "Alex Kim", "quote": "o", "text": "stop"})
        self.assertEqual(ambiguous["code"], "comment_not_unique")
        draft, filled = self.fill("comment", {"url": POST, "text": "once"})
        self.assertEqual(self.call("submit", draft, "--confirm", "deadbeef")["code"], "confirm_mismatch")
        self.call("read", "comments", "--url", POST)
        self.assertEqual(self.call("submit", draft, "--confirm", filled["confirm_code"])["code"], "page_changed")
        self.mode("reject")
        self.assertEqual(self.publish("comment", {"url": POST, "text": "refused"})["code"], "result_unknown")
        self.mode()
        self.assertNotIn("refused", [entry.get("text") for entry in self.state()])

    def test_3a_check_shown_at_the_same_address_stops(self):
        self.mode("captcha_in_place")
        draft = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "must not be sent either"}))
        filled = self.call("fill", draft["draft"])
        self.mode()
        for pause in self.home.rglob("paused-until.json"):
            pause.unlink()
        # prepare 의 세션 확인에서 이미 알아챔 > 정지 기간 시작
        self.assertIn(filled["code"], ("protection_check", "paused_after_check"), filled)

    def test_3b_protection_check_stops_and_is_not_retried(self):
        # LinkedIn's security check: stop with a plain answer, no sign-in retry, nothing sent
        sent_before = len(self.state())
        draft = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "must not be sent"}))
        self.mode("protection")
        filled = self.call("fill", draft["draft"])
        self.mode()
        self.assertEqual(filled["code"], "protection_check")
        self.assertIn("nothing was sent", filled["error"])
        self.assertEqual(len(self.state()), sent_before)
        # one day off the site after a check: the next run is refused before any page opens, with what the user does
        again = self.call("read", "posts")
        self.assertEqual(again["code"], "paused_after_check", again)
        self.assertIn("security check", again["next"])
        for pause in self.home.rglob("paused-until.json"):
            pause.unlink()

    def test_3c_a_write_needs_the_saved_account(self):
        # dry run (fill) included: nothing is entered when the member is wrong, unreadable or not saved yet
        sent_before = len(self.state())
        for mode, saved, code in (("member_other", "fixture-member", "wrong_account"),
                                  ("member_hidden", "fixture-member", "account_unreadable"),
                                  ("", "", "account_not_saved")):
            with self.subTest(code):
                self.mode(*filter(None, [mode]))
                if saved:
                    self.call("config", "set", "--key", "expected_account", "--value", saved)
                else:
                    self.call("config", "unset", "--key", "expected_account")
                answer = self.fill("post", {"text": "must not be entered"})[1]
                self.assertEqual(answer["code"], code, answer)
        self.assertIn("config set --key expected_account --value fixture-member", answer["next"])
        self.mode()
        self.call("config", "set", "--key", "expected_account", "--value", "fixture-member")
        self.assertEqual(len(self.state()), sent_before)

    def test_4_reads_and_writing(self):
        self.mode()
        self.assertTrue(self.call("read", "comments", "--url", POST)["comments"])
        self.assertTrue(self.call("read", "honors")["ok"])
        self.call("topics", "add", "--title", "Graduate school admission", "--category", "career")
        self.assertEqual(self.call("topics", "list")["total"], 1)
        flags = self.call("check", stdin="Excited to announce a game-changer")["flags"]
        self.assertTrue(flags)

    def test_5_audience_choices(self):
        self.mode()
        self.assertEqual(self.publish("post", {"text": "Default audience"})["code"], "ok")
        self.assertEqual(self.publish("post", {"text": "Open audience", "visibility": "anyone",
                                               "comments": "off"})["code"], "ok")
        sent = {e["text"]: (e["visibility"], e["comments"]) for e in self.state() if e["kind"] == "post"}
        self.assertEqual(sent["Default audience"], ("Post to Connections only", "Comments: Connections only"))
        self.assertEqual(sent["Open audience"], ("Post to Anyone", "Comments: Off"))
        refused = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "x", "comments": "anyone"}))
        self.assertEqual(refused["code"], "bad_input", refused)
        self.call("config", "set", "--key", "post_visibility", "--value", "anyone")
        draft = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "x"}))
        self.assertIn("visibility: anyone", draft["preview"])
        self.call("config", "unset", "--key", "post_visibility")

    def test_5b_comment_control_label_and_radio(self):
        posts_before = len([e for e in self.state() if e["kind"] == "post"])
        self.mode("lying_label")  # the label shows the choice, another radio is checked
        _, disagree = self.fill("post", {"text": "Label and radio disagree", "comments": "off"})
        self.assertEqual(disagree["code"], "choice_mismatch", disagree)
        self.mode("stale_label")  # the page ignores the choice
        _, failed = self.fill("post", {"text": "Choice fails", "comments": "connections"})
        self.assertEqual(failed["code"], "choice_not_set", failed)
        self.mode()  # label and radio agree
        self.assertEqual(self.publish("post", {"text": "Label and radio agree", "comments": "connections"})["code"], "ok")
        sent = [e["text"] for e in self.state() if e["kind"] == "post"]
        self.assertEqual(len(sent), posts_before + 1, sent)
        self.assertEqual(sent[-1], "Label and radio agree")

    def test_6_delete_own(self):
        self.mode()
        self.assertEqual(self.publish("post", {"text": "Delete me soon"})["code"], "ok")
        mine = next(p for p in self.call("read", "posts")["posts"] if p["text"] == "Delete me soon")
        _, wrong = self.fill("post-delete", {"activity": mine["activity"], "quote": "another text"})
        self.assertEqual(wrong["code"], "quote_mismatch", wrong)
        result = self.publish("post-delete", {"activity": mine["url"], "quote": "Delete me"})
        self.assertEqual(result["code"], "ok", result)
        self.assertNotIn(mine["activity"], [p["activity"] for p in self.call("read", "posts")["posts"]])
        removed = self.publish("comment-delete", {"url": POST, "author": "Sam Lee", "quote": "very nice"})
        self.assertEqual(removed["code"], "ok", removed)
        self.assertEqual([e["who"] for e in self.state() if e["kind"] == "comment-delete"], ["Sam Lee"])

    def test_7_account_reads(self):
        self.mode()
        stats = self.call("read", "post-stats")
        self.assertEqual((stats["stats"]["impressions"], stats["stats"]["reactions"], stats["stats"]["in_network"]),
                         (296, 9, "55%"), stats)
        viewers = self.call("read", "viewers")
        self.assertEqual((viewers["total"], viewers["premium_limited"], len(viewers["viewers"])), (66, True, 1), viewers)
        self.assertEqual([n["age"] for n in self.call("read", "notifications")["notifications"]], ["2h", "1d"])
        self.assertEqual(len(self.call("read", "notifications", "--limit", "1")["notifications"]), 1)
        self.assertEqual(self.call("read", "notifications", "--limit", "0")["code"], "bad_args")
        self.mode("premium")
        self.assertEqual(self.call("read", "viewers")["code"], "needs_premium")
        self.mode()

    def test_7a_photo_change_needs_a_saved_copy_first(self):
        self.mode()
        values = json.dumps({"image": self.image})
        self.assertEqual(self.call("prepare", "photo", "--input", "-", stdin=values)["code"], "photo_backup_missing")
        saved = self.call("read", "photo-current")
        self.assertTrue(saved.get("has_photo"), saved)
        self.assertEqual(Path(saved["undo_image"]).read_bytes()[:4], b"\x89PNG")
        self.assertIn("draft", self.call("prepare", "photo", "--input", "-", stdin=values))

    def test_7b_post_stats_waits_for_late_discovery(self):
        self.mode("late_discovery")
        late = self.call("read", "post-stats")
        self.assertTrue(late["ok"], late)
        self.assertEqual((late["stats"]["members_reached"], late["stats"]["in_network"],
                          late["stats"]["out_of_network"]), (112, "55%", "45%"), late)
        self.mode("no_discovery")
        missing = self.call("read", "post-stats")
        self.assertEqual(missing["code"], "stats_incomplete", missing)
        self.assertIn("members_reached", missing["missing"])
        self.mode()

    def test_8_site_check(self):
        self.mode()
        self.assertTrue(self.call("doctor", "--site")["ok"])
        self.mode("drift")
        broken = self.call("doctor", "--site")
        self.assertEqual(broken["code"], "selector_drift", broken)
        self.assertIn("Write something", broken["checks"][0]["candidates"])
        self.mode()


if __name__ == "__main__":
    unittest.main()

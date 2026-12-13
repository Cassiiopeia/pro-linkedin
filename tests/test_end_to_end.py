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
PORT = 8765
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
                ("cert-add", {"name": "AWS SAA", "organization": "AWS", "month": 3, "year": 2026})):
            with self.subTest(action):
                result = self.publish(action, fields)
                self.assertEqual(result["code"], "ok", result)
        self.assertEqual([entry["to"] for entry in self.state() if entry["kind"] == "reply"],
                         ["Sam Lee: Agreed, very nice"])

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

    def test_4_reads_and_writing(self):
        self.mode()
        self.assertTrue(self.call("read", "comments", "--url", POST)["comments"])
        self.assertTrue(self.call("read", "honors")["ok"])
        self.call("topics", "add", "--title", "Graduate school admission", "--category", "career")
        self.assertEqual(self.call("topics", "list")["total"], 1)
        flags = self.call("check", stdin="Excited to announce a game-changer")["flags"]
        self.assertTrue(flags)


if __name__ == "__main__":
    unittest.main()

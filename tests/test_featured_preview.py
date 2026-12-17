"""featured preview: made-up products > best picture per card > one row picture > one plan file; change one card"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
sys.path.insert(0, str(ROOT / "skills" / "pro-linkedin" / "scripts"))

try:
    from PIL import Image, ImageDraw
except ImportError:  # Pillow comes with `setup`; without it the test cannot run
    Image = None


def picture(path: Path, size: tuple, colour: str) -> None:
    image = Image.new("RGB", size, colour)
    draw = ImageDraw.Draw(image)
    for row in range(5):
        draw.rectangle([size[0] // 8, size[1] // 10 + row * size[1] // 6, size[0] * 7 // 8, size[1] // 6 + row * size[1] // 6], fill="white")
    image.save(path)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@unittest.skipIf(Image is None, "Pillow is not installed")
class FeaturedPreviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site, cls.home = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(cls.site)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.base = f"http://127.0.0.1:{server.server_port}"
        picture(cls.site / "share.png", (1200, 627), "#0b6e4f")
        picture(cls.site / "share_ko.png", (1200, 627), "#7a2e8c")
        picture(cls.site / "tall.png", (720, 1400), "#c2410c")
        (cls.site / "ko.html").write_text('<meta property="og:image" content="share_ko.png"><meta property="og:site_name" content="재고 도우미">', encoding="utf-8")
        (cls.site / "stock.html").write_text('<link rel="alternate" hreflang="ko" href="ko.html"><meta property="og:image" content="share.png">', encoding="utf-8")
        (cls.site / "meals.html").write_text('<meta property="og:image" content="tall.png">', encoding="utf-8")
        cls.env = {**os.environ, "PRO_LINKEDIN_HOME": str(cls.home), "PRO_LINKEDIN_SHOTS_ALLOW_LOCAL": "1", "PYTHONIOENCODING": "utf-8"}
        cls.run_cli("config", "set", "--key", "expected_account", "--value", "made-up-member")

    @classmethod
    def run_cli(cls, *args, stdin=None):
        done = subprocess.run([sys.executable, str(CLI), *args], input=stdin, env=cls.env, capture_output=True, text=True, encoding="utf-8", timeout=600)
        if not done.stdout.strip():
            raise AssertionError(done.stderr[-800:])
        return json.loads(done.stdout.strip().splitlines()[-1])

    def plan(self):
        os.environ["PRO_LINKEDIN_HOME"] = str(self.home)
        from linkedin_ops import set_plan
        return set_plan.load()

    def test_row_of_cards_then_one_changed(self):
        spec = {"headline": "Developer who keeps stock counts right", "about": "I build small tools.", "cards": [
            {"title": "재고 도우미", "description": "창고 재고를 세는 도구", "link": self.base + "/stock.html"},
            {"title": "식단 알림", "description": "아침마다 오늘 식단을 보내 주는 봇 " * 6, "link": self.base + "/meals.html"}]}
        done = self.run_cli("featured", "preview", "--input", "-", stdin=json.dumps(spec))
        self.assertTrue(done["ok"], done)
        self.assertTrue(Path(done["picture"]).stat().st_size > 5000)
        self.assertEqual([card["made"] for card in done["cards"]], ["share_picture", "composed from share_picture"])
        self.assertEqual(done["cards"][0]["page_name"], "재고 도우미")
        self.assertIn("cut", done["cards"][1]["dropped"][0]["why"])
        plan, why = self.plan()
        self.assertIsNone(why)
        self.assertEqual([entry["section"] for entry in plan["entries"]], ["headline", "about", "featured", "featured"])
        self.assertEqual(done["hidden_names"], [])
        first = Path(plan["entries"][2]["values"]["image"])
        self.assertEqual(Image.open(first).getpixel((2, 2))[:3], (122, 46, 140))  # 한국어 페이지의 그림
        with Image.open(plan["entries"][3]["values"]["image"]) as composed:
            self.assertEqual(composed.size, (1200, 627))

        before = first.read_bytes()
        changed = self.run_cli("featured", "preview", "--change", "2", "--picture", str(self.site / "share.png"))
        self.assertEqual([card["card"] for card in changed["cards"]], [2], changed)
        self.assertEqual(changed["cards"][0]["made"], "given")
        self.assertNotEqual(changed["confirm_code"], done["confirm_code"])
        self.assertEqual(first.read_bytes(), before)

        spec["cards"][1]["title"] = "아침마다 잊지 않게 오늘의 식단을 챙겨 주는 도우미 | 식단 알림"
        cut = self.run_cli("featured", "preview", "--input", "-", stdin=json.dumps(spec))
        self.assertEqual([(row["card"], row["name"]) for row in cut["hidden_names"]], [(2, "식단 알림")], cut)

        first = Path(self.plan()[0]["entries"][2]["values"]["image"])
        picture(first, (1200, 627), "#000000")  # 보여 준 뒤에 그림이 바뀜
        self.assertIn("picture changed", self.plan()[1])


if __name__ == "__main__":
    unittest.main()

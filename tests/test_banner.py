"""Banner: wrong specs are refused before Chrome starts; a good one is 1584x396 and inside every safe zone; text on a zone fails"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from linkedin_ops import banner, chrome  # noqa: E402
from png_fixture import write_plain_png  # noqa: E402


class BannerTemplates(unittest.TestCase):
    def test_bad_specs_are_refused_without_a_browser(self):
        too_long = banner.build({"template": "topic", "text": "one two three four five six"}, None)
        self.assertEqual(too_long["code"], "bad_banner_spec")
        no_proof = banner.build({"template": "proof", "text": "내가 만든 앱"}, None)
        self.assertIn("proof_image", no_proof["summary"])

    def test_good_banner_is_exact_size_and_passes_every_check(self):
        try:
            chrome.executable()
        except chrome.BrowserError:
            self.skipTest("no Chrome on this computer")
        with tempfile.TemporaryDirectory() as folder:
            ground, screenshot, out = Path(folder, "g.png"), Path(folder, "s.png"), Path(folder, "out.png")
            write_plain_png(ground)
            write_plain_png(screenshot, rgb=(220, 230, 240))
            result = banner.build({"template": "proof", "text": "느린 쿼리를 고칩니다", "ground": str(ground),
                                   "proof_image": str(screenshot)}, str(out))
            self.assertTrue(result["ok"], result)
            self.assertEqual(banner.png_size(out), (1584, 396))
            self.assertEqual(result["tone"], "light")  # dark ground > white text

    def test_text_on_the_photo_zone_fails(self):
        rules = banner.load_rules()
        on_photo = {"left": 40, "right": 300, "top": 220, "bottom": 300, "fontSize": 52, "lines": 1}
        failed = {c["name"] for c in banner.check_safe_zones(on_photo, rules) if not c["passed"]}
        self.assertIn("clear_of_desktop_photo", failed)
        self.assertIn("inside_phone_crop", failed)


if __name__ == "__main__":
    unittest.main()

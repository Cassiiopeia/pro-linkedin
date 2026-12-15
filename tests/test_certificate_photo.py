"""Certificate photo: a masked box must really be black in the prepared file, and the original must stay as it was"""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))

try:
    from PIL import Image
except ImportError:  # Pillow comes with `setup`; without it the test cannot run
    Image = None

from linkedin_ops import certificate_photo  # noqa: E402


@unittest.skipIf(Image is None, "Pillow missing")
class CertificatePhotoTest(unittest.TestCase):
    def test_masked_box_is_black_and_original_is_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder, "c.png"), Path(folder, "out.jpg")
            Image.new("RGB", (400, 200), (250, 250, 250)).save(source)
            before = hashlib.sha256(source.read_bytes()).hexdigest()
            facts = certificate_photo.prepare_image(source, target, 0, None, ["0.5,0.5,0.25,0.25"])
            prepared = Image.open(target)
            self.assertEqual(facts["masked_boxes"], 1)
            self.assertLess(sum(prepared.getpixel((int(prepared.width * 0.6), int(prepared.height * 0.6)))), 60)
            self.assertGreater(sum(prepared.getpixel((10, 10))), 600)
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)
            self.assertFalse(prepared.getexif())

    def test_a_box_outside_the_image_is_refused(self):
        with self.assertRaises(ValueError):
            certificate_photo._parse_box("0.8,0.8,0.5,0.5")


if __name__ == "__main__":
    unittest.main()

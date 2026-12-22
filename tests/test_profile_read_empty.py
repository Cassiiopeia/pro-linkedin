"""A section missing from the first screen may just not be drawn yet: only its own page can say it is empty"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import profile_read  # noqa: E402


def _fake_page(url, folder, name, want_images):
    if name == "profile":  # 첫 화면: 경력만 그려짐
        dump = {"sections": [{"name": "Experience", "text": "Experience\nDeveloper", "items": ["Developer"]}], "text": "", "items": []}
    else:
        items = ["Grand prize"] if name == "honors" else []
        dump = {"sections": [], "text": "Nothing to see for now", "items": items}
    return {"ok": True, "page_loads": 1, "url_path": url, "dump": dump, "is_complete": True}


class SectionsBelowTheFirstScreen(unittest.TestCase):
    def test_empty_only_after_the_detail_page_was_opened(self):
        with mock.patch.object(profile_read, "_page", _fake_page), \
                mock.patch.object(profile_read, "_contact_links", lambda slug: {"ok": False}), \
                mock.patch.object(profile_read.time, "sleep"), tempfile.TemporaryDirectory() as out:
            result = profile_read.read_profile(out)
        self.assertEqual(result["counts"]["honors"], 1)
        self.assertIn("skills", result["summary"].split("empty: ")[1])
        self.assertNotIn("honors", result["summary"].split("empty: ")[1].split(", not read")[0])


if __name__ == "__main__":
    unittest.main()

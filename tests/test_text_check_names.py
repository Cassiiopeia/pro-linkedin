"""A headline must not name a tool the user never mentioned"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import profile_text  # noqa: E402


def _names(variant):
    answer = profile_text.check_variants({"kind": "headline", "level": "beginner", "facts": {"role": "backend newcomer", "skills": ["Spring"]}, "variants": [variant]})
    return [p["detail"] for p in answer["variants"][0]["problems"] if p["check"] == "name_not_in_facts"]


class UnsaidTools(unittest.TestCase):
    def test_korean_and_english(self):
        self.assertEqual(len(_names("Kubernetes와 Kafka를 다루는 백엔드 신입")), 2)
        self.assertEqual(_names("Spring으로 서비스를 만드는 백엔드 신입"), [])
        self.assertEqual(len(_names("Backend newcomer building services with Java and Spring")), 1)


if __name__ == "__main__":
    unittest.main()

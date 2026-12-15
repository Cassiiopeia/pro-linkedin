"""Ad check: an ad-like text is flagged; plain work text and a seller with checkable work are not"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import adcheck  # noqa: E402

AD_LIKE_TEXT = ("Helping 10,000+ people 10X their career | #1 mentor | Free masterclass, DM me 'START'. "
                "Agree? Comment YES below and I will send you my course link. 열정적인 최고의 멘토입니다.")
PLAIN_WORK_TEXTS = [
    "백엔드 개발자 | Java · Spring · PostgreSQL | 주문 목록 응답 1.8초 → 0.2초 단축",
    "컴퓨터공학과 3학년 | Flutter · Java | 스터디 그룹 앱 제작 | 2027 여름 인턴 지원 중",
    "Staff engineer, payments platform | Moved 40 services to Kubernetes with no customer-facing outage",
]
SELLER_WITH_CHECKABLE_WORK = ("I write books and run a course on Node.js. Everything is public: https://example.org/blog "
                              "and the open-source library I maintain. Limited seats for the next course.")


class AdCheck(unittest.TestCase):
    def test_ad_like_text_is_flagged_with_reasons(self):
        result = adcheck.check_text(AD_LIKE_TEXT)
        self.assertTrue(result["is_ad_like"])
        self.assertFalse(result["has_checkable_proof"])
        self.assertTrue({"dm_bait", "comment_bait", "sales_offer"} <= {hit["rule"] for hit in result["hits"]})

    def test_plain_work_text_is_not_flagged(self):
        for text in PLAIN_WORK_TEXTS:
            self.assertFalse(adcheck.check_text(text)["is_ad_like"], text)

    def test_selling_with_checkable_work_is_not_flagged(self):
        result = adcheck.check_text(SELLER_WITH_CHECKABLE_WORK)
        self.assertTrue(result["has_checkable_proof"])
        self.assertFalse(result["is_ad_like"])


if __name__ == "__main__":
    unittest.main()

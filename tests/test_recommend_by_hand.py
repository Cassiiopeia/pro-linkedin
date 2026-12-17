"""실제 사이트: 헤드라인·소개는 미리 알리고, 글과 붙여 넣을 곳을 줌 (접속 없음)"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"


def run(home: str, *args: str) -> dict:
    # 주소를 비우면 실제 사이트 취급. 여기서 부르는 명령은 전부 접속하지 않음
    env = {**{k: v for k, v in os.environ.items() if k != "PRO_LINKEDIN_BASE_URL"}, "PRO_LINKEDIN_HOME": home}
    done = subprocess.run([sys.executable, str(CLI), *args], env=env, capture_output=True, text=True, encoding="utf-8")
    return json.loads(done.stdout)


class ByHandTest(unittest.TestCase):
    def test_headline_is_announced_early_and_handed_over_never_written(self):
        with tempfile.TemporaryDirectory() as home:
            profile = Path(home) / "profile.json"
            profile.write_text(json.dumps({"account": "made-up-member", "snapshot": {"headline": "Developer", "about": "I work hard."}}), encoding="utf-8")
            run(home, "config", "set", "--key", "expected_account", "--value", "made-up-member")
            run(home, "recommend", "--input", str(profile), "--lang", "ko")
            text = "재고를 다루는 도구를 만드는 개발자"
            drafted = run(home, "recommend", "draft", "--id", "headline", "--value", text)
            self.assertIn("card", drafted, drafted)
            self.assertIn("아직 LinkedIn에 넣지 못해요", drafted["card"]["note"])
            run(home, "recommend", "decide", "--id", "headline", "--answer", "네")
            for result in (run(home, "recommend", "final"), run(home, "profile", "apply", "--approved")):
                self.assertIn(text, result["say"])
                self.assertIn("휴대폰 앱", result["say"])
                self.assertEqual(result["by_hand"][0]["section"], "headline")
            self.assertEqual(result["code"], "not_learned")


    def test_first_write_asks_about_the_account_and_a_chat_draft_is_kept_for_later(self):
        with tempfile.TemporaryDirectory() as home:
            profile = Path(home) / "profile.json"
            profile.write_text(json.dumps({"account": "made-up-member", "snapshot": {"headline": "Developer", "about": "I work hard."}}), encoding="utf-8")
            run(home, "recommend", "--input", str(profile), "--lang", "ko")
            run(home, "recommend", "draft", "--id", "headline", "--value", "재고를 다루는 도구를 만드는 개발자")
            run(home, "recommend", "decide", "--id", "headline", "--answer", "네")
            run(home, "recommend", "final")
            self.assertEqual(run(home, "profile", "apply", "--approved")["code"], "account_not_saved")
            added = run(home, "topics", "add", "--title", "made-up topic")["topic"]["id"]
            run(home, "topics", "set", "--id", added, "--status", "later", "--text", "made-up draft")
            self.assertEqual(run(home, "topics", "list")["later"][0]["text"], "made-up draft")


if __name__ == "__main__":
    unittest.main()

"""Whatever goes wrong, the command answers in JSON and never claims a press that it cannot know"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
import linkedin_cli  # noqa: E402
from linkedin_ops import commands  # noqa: E402


class ErrorsAreJson(unittest.TestCase):
    def test_page_failure_is_an_answer(self):
        failure = type("Error", (Exception,), {"__module__": "playwright._impl._errors"})("Page.goto: net::ERR_X\nCall log:")
        with mock.patch.object(commands, "status_command", side_effect=failure):
            answer = linkedin_cli.run(["status"])
        self.assertEqual(answer["code"], "page_failed")
        self.assertNotIn("pressed", answer)
        self.assertNotIn("Call log", answer["error"])


if __name__ == "__main__":
    unittest.main()

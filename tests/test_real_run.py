"""tools/real_run.py on the fixture site, twice in a row: leftover delete, plan with a planned stop, undo, compare, learn"""
import json
import subprocess
import sys
import unittest

from fixture_case import ROOT, FixtureCase


class RealRun(FixtureCase):
    def run_once(self) -> dict:
        self.publish("education-add", {"school": "leftover school", "start_year": "2018", "end_year": "2022"})
        entries = self.call("read", "education")["entries"]
        leftover = next(row["id"] for row in entries if "leftover school" in row["text"])
        params = self.home / "run.json"
        params.write_text(json.dumps({"leftover": {"id": leftover, "school": "leftover school"}}), encoding="utf-8")
        return self.runner(params, self.home)

    def runner(self, params, identity_home) -> dict:
        done = subprocess.run([sys.executable, str(ROOT / "tools" / "real_run.py"), "--params", str(params),
                               "--identity-home", str(identity_home)], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=self.env, timeout=900)
        return json.loads(done.stdout.strip().splitlines()[-1])

    def test_0_another_account_gets_no_write_and_no_name_is_printed(self):
        params = self.home / "none.json"
        params.write_text(json.dumps({"leftover": None}), encoding="utf-8")
        before = self.state()
        self.mode("member_other")
        try:
            result = self.runner(params, self.home)
        finally:
            self.mode()
        self.assertIn("not_the_test_account", result["summary"], result)
        self.assertEqual(self.state(), before)
        self.assertNotIn("other-member", json.dumps(result))
        self.assertNotIn("fixture-member", json.dumps(result))

    def test_two_runs_in_a_row_are_green_and_leave_nothing(self):
        for round_number in (1, 2):
            with self.subTest(round_number):
                result = self.run_once()
                rows = {row["function"]: row for row in result["rows"]}
                self.assertTrue(result["ok"], result)
                self.assertEqual(result["left_on_the_account"], [])
                self.assertEqual(rows["compare with the baseline"]["result"], "identical")
                self.assertIn("notify switch off before save", rows["education-add"]["result"])
                self.assertIn("nothing pressed", rows["learn headline (look only)"]["result"])
                for what in ("honors", "certifications", "education"):
                    self.assertEqual(self.call("read", what)["entries"], [], what)
                print(f"\nrun {round_number}: {result['page_loads']} page loads (limit of steps a-c: 60, plus the look-only step)")


if __name__ == "__main__":
    unittest.main()

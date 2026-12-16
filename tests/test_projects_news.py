"""projects new: nothing on the first look, then only what appeared, once"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
OLD = {"name": "shop", "full_name": "maker/shop", "url": "https://example.com/shop", "needs_ok": False, "last_activity": "2026-01-02",
       "created": "2025-01-01", "releases": ["v1"], "awards": [], "links": []}


class ProjectsNewTest(unittest.TestCase):
    def test_only_new_things_once(self):
        with tempfile.TemporaryDirectory() as home:
            scan = Path(home) / "scan.json"

            def look(*projects) -> dict:
                scan.write_text(json.dumps({"projects": list(projects)}), encoding="utf-8")
                done = subprocess.run([sys.executable, str(CLI), "projects", "new", "--scan", str(scan)], capture_output=True, text=True,
                                      encoding="utf-8", env={**os.environ, "PRO_LINKEDIN_HOME": home}, timeout=60)
                return json.loads(done.stdout)

            self.assertEqual(look(OLD)["new"], [])
            later = {**OLD, "releases": ["v2", "v1"], "awards": ["Winner of the contest"]}
            old_but_first_seen = {**OLD, "name": "attic", "full_name": "maker/attic", "releases": []}
            kinds = [row["kind"] for row in look(later, old_but_first_seen)["new"]]
            self.assertEqual(kinds, ["award", "release"])
            self.assertEqual(look(later)["new"], [])


if __name__ == "__main__":
    unittest.main()

"""Store apps found by package id (made-up repositories); a public app ranks above a library"""
import base64
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import projects_rank, projects_scan, projects_store_ids  # noqa: E402

FILES = {
    "android/app/build.gradle.kts": 'android { defaultConfig { applicationId = "dev.acme.notes" } }',
    "app.json": '{"expo": {"android": {"package": "com.example.demo"}, "ios": {"bundleIdentifier": "dev.acme.notes.ios"}}}',
    "ios/Runner.xcodeproj/project.pbxproj": "PRODUCT_BUNDLE_IDENTIFIER = dev.acme.notes.ios;\nPRODUCT_BUNDLE_IDENTIFIER = dev.acme.notes.RunnerTests;",
}


class FakeClient:
    def get(self, path):
        name = path.split("/contents/", 1)[1]
        return {"content": base64.b64encode(FILES[name].encode()).decode()} if name in FILES else None


class StoreIdsTest(unittest.TestCase):
    def test_ids_come_from_build_files_without_placeholders_and_test_targets(self):
        ids = projects_store_ids.package_ids(FakeClient(), "acme/notes-app", list(FILES) + ["node_modules/x/app.json"])
        self.assertEqual(ids, {"android": ["dev.acme.notes"], "ios": ["dev.acme.notes.ios"]})

    def test_only_published_apps_become_store_links(self):
        def answer(url):
            if "play.google.com" in url:
                return (200, b"") if url.endswith("dev.acme.notes") else (404, b"")
            return 200, json.dumps({"results": [{"trackViewUrl": "https://apps.apple.com/kr/app/notes/id1?uo=4"}]}).encode()
        with mock.patch.object(projects_store_ids, "fetch", side_effect=answer):
            links = projects_store_ids.live_store_links({"android": ["dev.acme.notes", "dev.acme.unpublished"], "ios": ["dev.acme.notes.ios"]})
        self.assertEqual([link["url"] for link in links], [projects_store_ids.PLAY_DETAILS_URL + "dev.acme.notes", "https://apps.apple.com/kr/app/notes/id1"])

    def test_public_app_ranks_above_a_library(self):
        points = projects_scan.load_rules()["points"]
        base = {"own_share": 1.0, "own_commits": 40, "last_activity": "2026-12-01", "stars": 0}
        app = {**base, "links": [{"url": "https://play.google.com/store/apps/details?id=x.y", "is_live": True, "is_store": True}]}
        library = {**base, "links": [{"url": "https://www.npmjs.com/package/lib", "is_live": True, "is_store": True}]}
        app_score, app_reasons = projects_rank.score(app, points, "en")
        library_score, _ = projects_rank.score(library, points, "en")
        self.assertGreater(app_score, library_score)
        self.assertIn("on a store and reachable", app_reasons)


if __name__ == "__main__":
    unittest.main()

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

    def ask(self, answers, ids=None, **project):
        """Store answers: {url part: (status, body)}; the project is made up"""
        def answer(url):
            return next((value for part, value in answers.items() if part in url), (404, b""))
        with mock.patch.object(projects_store_ids, "fetch", side_effect=answer):
            return projects_store_ids.live_store_links(ids or {"android": ["dev.acme.notes"], "ios": []},
                                                       {"name": "notes-app", "owner": "acme", "own_share": 0.8, **project}, {})

    def play(self, title="Notes - Apps on Google Play"):
        return 200, f"<html><title>{title}</title></html>".encode()

    def test_a_published_app_that_fits_is_sure_and_unpublished_ids_are_dropped(self):
        got = self.ask({"id=dev.acme.notes": self.play()}, {"android": ["dev.acme.notes", "dev.acme.unpublished"], "ios": []})
        self.assertEqual([(l["url"], l["needs_confirm"]) for l in got["links"]], [(projects_store_ids.PLAY_DETAILS_URL + "dev.acme.notes", False)])

    def test_a_copied_id_of_somebody_elses_app_is_asked_not_shown(self):
        got = self.ask({"id=dev.acme.notes": self.play("Tulip Gallery - Apps on Google Play")}, None, name="photo-sample", owner="acme")
        self.assertTrue(got["links"][0]["needs_confirm"], got)
        self.assertTrue(self.ask({"id=dev.acme.notes": self.play()}, None, is_fork=True)["links"][0]["needs_confirm"])
        self.assertTrue(self.ask({"id=dev.acme.notes": self.play()}, None, own_share=0.05)["links"][0]["needs_confirm"])

    def test_korean_store_title_matches_the_app_display_name_of_a_latin_repository(self):
        title = self.play("노트 앱: 메모를 가볍게 - Apps on Google Play")
        asked = self.ask({"id=dev.acme.notes": title}, None, name="notes-app", owner="acme", display_names=["Notes app"])
        self.assertTrue(asked["links"][0]["needs_confirm"], "a Latin name does not equal the Korean title")
        sure = self.ask({"id=dev.acme.notes": title}, {"android": ["dev.acme.notes"], "ios": []}, name="x-repo", owner="club", display_names=["Notes", "노트  앱"])
        self.assertFalse(sure["links"][0]["needs_confirm"], sure)
        self.assertTrue(projects_store_ids.is_same_name("My Notes: quick memos", ["my notes"]))

    def test_all_open_apps_go_into_one_question(self):
        link = {"url": "https://play.google.com/store/apps/details?id=a.b", "needs_confirm": True, "confirm_reason": "store title does not fit the repository", "store_title": "A"}
        projects = [{"full_name": f"acme/app-{n}", "links": [link]} for n in range(3)] + [{"full_name": "acme/lib", "links": []}]
        question = projects_scan.store_question(projects)
        self.assertEqual(len(question["apps"]), 3)
        self.assertIsNone(projects_scan.store_question(projects[3:]))

    def test_test_ids_and_pre_registration_do_not_count(self):
        ids = projects_store_ids.package_ids(FakeClient(), "acme/notes-app", ["android/app/build.gradle.kts"])
        self.assertEqual(ids["android"], ["dev.acme.notes"])
        for test_id in ("dev.acme.notes.dev", "dev.acme.notes.devtest", "dev.acme.notes.debug"):
            self.assertTrue(projects_store_ids.PLACEHOLDER_ID.search(test_id), test_id)
        self.assertEqual(self.ask({"id=dev.acme.notes": (200, b"<title>Notes</title> Pre-register now")})["links"], [])
        future = json.dumps({"results": [{"trackViewUrl": "https://apps.apple.com/x/id1", "trackName": "Notes", "releaseDate": "2999-01-01T00:00:00Z"}]}).encode()
        self.assertEqual(self.ask({"bundleId": (200, future)}, {"android": [], "ios": ["dev.acme.notes"]})["links"], [])

    def test_an_unanswered_store_is_not_checked_not_no_site(self):
        for status in (0, 429, 503):
            got = self.ask({"id=dev.acme.notes": (status, b"")})
            self.assertEqual((got["links"], got["not_checked"]), ([], ["dev.acme.notes"]), status)
        self.assertEqual(self.ask({})["not_checked"], [])  # a real 404 is a checked "not published"

    def test_the_same_id_is_asked_once(self):
        cache, calls = {}, []
        with mock.patch.object(projects_store_ids, "fetch", side_effect=lambda url: calls.append(url) or self.play()):
            for _ in range(2):
                projects_store_ids.live_store_links({"android": ["dev.acme.notes"], "ios": []}, {"name": "notes-app", "own_share": 0.8}, cache)
        self.assertEqual(len(calls), 1)

    def test_public_app_ranks_above_a_library(self):
        points = projects_scan.load_rules()["points"]
        base = {"own_share": 1.0, "own_commits": 40, "last_activity": "2026-12-01", "stars": 0}
        app = {**base, "links": [{"url": "https://play.google.com/store/apps/details?id=x.y", "is_live": True, "is_store": True}]}
        library = {**base, "links": [{"url": "https://www.npmjs.com/package/lib", "is_live": True, "is_store": True}]}
        app_score, app_reasons = projects_rank.score(app, points, "en")
        library_score, _ = projects_rank.score(library, points, "en")
        self.assertGreater(app_score, library_score)
        self.assertIn("on a store and reachable", app_reasons)

    def test_a_small_share_does_not_hide_behind_store_points(self):
        points = projects_scan.load_rules()["points"]
        store = [{"url": "https://play.google.com/store/apps/details?id=x.y", "is_live": True, "is_store": True}]
        base = {"own_commits": 20, "last_activity": "2026-12-01", "stars": 0, "has_tests": True, "has_ci": True, "releases": ["v1"]}
        small_share_app = projects_rank.score({**base, "own_share": 0.05, "links": store}, points, "en")[0]
        main_project = projects_rank.score({**base, "own_share": 0.9, "links": []}, points, "en")[0]
        self.assertLess(small_share_app, main_project)

    def test_an_unconfirmed_store_app_gets_no_store_points_and_says_to_ask(self):
        points = projects_scan.load_rules()["points"]
        unconfirmed = [{"url": "https://play.google.com/store/apps/details?id=x.y", "is_live": True, "is_store": True, "needs_confirm": True}]
        score, reasons = projects_rank.score({"own_share": 0.8, "own_commits": 5, "last_activity": "2026-12-01", "links": unconfirmed}, points, "en")
        self.assertNotIn("on a store and reachable", reasons)
        self.assertTrue(any("ask the user" in reason for reason in reasons))


if __name__ == "__main__":
    unittest.main()

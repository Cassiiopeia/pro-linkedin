"""Featured: a list of cards with one yes, entered one by one in order, going on after a stop (test site, English and Korean)"""
import json
import unittest
import urllib.request

from fixture_case import FixtureCase
from png_fixture import write_plain_png


class FeaturedList(FixtureCase):
    SITE = "fixture_featured.py"

    def cards(self, count=3, **more):
        return [{"title": f"Card {n}", "description": f"What it does, {n}", "link": f"https://example.com/{n}", **more} for n in range(1, count + 1)]

    def titles(self):
        return [card["title"] for card in json.loads(urllib.request.urlopen(self.base + "/__cards").read())]

    def plan(self, cards):
        planned = self.call("form", "plan", "featured", "--values", "-", stdin=json.dumps({"cards": cards}))
        self.assertIn("confirm_code", planned, planned)
        return planned["confirm_code"]

    def run_list(self, code, *more):
        return self.call("form", "run", "featured", "--confirm", code, *more)

    def test_three_cards_stand_in_the_order_of_the_list(self):
        for modes in (["empty"], ["empty", "ko", "slow"], ["empty", "by_dialog"], ["empty", "pencil", "ko"], ["empty", "late_preview"]):
            with self.subTest(modes=modes):
                self.mode(*modes)
                code = self.plan(self.cards())
                self.assertEqual(self.state(), [], "nothing is entered before the yes")
                done = self.run_list(code)
                self.assertTrue(done["ok"], done)
                self.assertTrue(done["is_in_order"], done)
                self.assertEqual(self.titles(), ["Card 1", "Card 2", "Card 3"])
                last = self.state()[-1]
                self.assertEqual((last["url"], last["description"], last["notify"]), ("https://example.com/1", "What it does, 1", False))
                again = self.run_list(code)
                self.assertTrue(again["ok"], again)
                self.assertEqual(len(self.state()), 3, "the same list is never entered twice")

    def test_without_an_open_form_no_box_of_the_page_is_named(self):
        self.mode("empty")
        opened = self.call("form", "open", "featured")
        self.assertEqual((opened["code"], opened["fields"], opened["title"]), ("form_not_open_yet", [], ""), opened)
        self.assertIn("Add a link", opened["buttons"])
        link = self.call("form", "press", "Add a link")
        self.assertEqual([field["label"] for field in link["fields"]], ["Paste or type a link to an article, file or video."], link)
        self.assertNotIn("screenshot", link)
        self.assertGreater(link["seconds"], 0)

    def test_the_approved_picture_goes_on_the_card(self):
        self.mode("empty")
        picture = self.home / "card.png"
        write_plain_png(picture, 1200, 627)
        done = self.run_list(self.plan(self.cards(1, picture=str(picture))))
        self.assertTrue(done["ok"], done)
        self.assertGreater(self.state()[-1]["picture"], 1000)

    def test_a_picture_changed_after_the_yes_is_not_entered(self):
        self.mode("empty")
        picture = self.home / "changed.png"
        write_plain_png(picture, 1200, 627)
        code = self.plan(self.cards(1, picture=str(picture)))
        write_plain_png(picture, 1200, 627, (200, 10, 10))
        self.assertEqual(self.run_list(code)["code"], "plan_changed")
        self.assertEqual(self.state(), [])

    def test_a_stop_gives_the_fields_and_the_same_command_goes_on(self):
        self.mode("empty", "odd_labels")
        code = self.plan(self.cards(2))
        stopped = self.run_list(code)
        self.assertEqual((stopped["code"], stopped["missing"]), ("fields_unclear", ["title", "description", "url"]), stopped)
        self.assertEqual(stopped["fields"][0]["label"], "Where is it?")
        further = self.run_list(code, "--names", json.dumps({"url": "Where is it?"}))
        self.assertEqual(further["missing"], ["title"], further)
        self.assertIn("What is it called", [field["label"] for field in further["fields"]])
        self.assertEqual(self.state(), [])
        done = self.run_list(code, "--names", json.dumps({"url": "Where is it?", "title": "What is it called"}))
        self.assertTrue(done["ok"], done)
        self.assertEqual(self.titles(), ["Card 1", "Card 2"])

    def test_a_save_that_is_not_seen_is_not_repeated(self):
        self.mode("empty", "lost")
        code = self.plan(self.cards(2))
        self.assertEqual(self.run_list(code)["code"], "result_unknown")
        self.mode()
        self.assertEqual(self.run_list(code)["code"], "entry_unknown")
        self.assertEqual(len(self.state()), 1)
        done = self.run_list(code, "--retry", "2")
        self.assertTrue(done["ok"], done)
        self.assertEqual(self.titles(), ["Card 1", "Card 2"])

    def test_refusal_wrong_account_and_wrong_code_save_nothing(self):
        self.mode("empty", "refuse")
        code = self.plan(self.cards(1))
        self.assertEqual(self.run_list("00000000")["code"], "confirm_mismatch")
        refused = self.run_list(code)
        self.assertEqual((refused["code"], refused["complaints"]), ("not_saved_yet", ["Please enter a valid title"]), refused)
        self.mode("empty", "member_other")
        self.assertEqual(self.run_list(code)["code"], "wrong_account")
        self.assertEqual(self.state(), [])

    def test_the_side_where_new_cards_go_is_learned(self):
        self.mode("empty", "oldest_first")
        try:
            done = self.run_list(self.plan(self.cards(2)))
            self.assertIs(done["is_in_order"], False, done)
            self.mode("empty", "oldest_first")
            done = self.run_list(self.plan(self.cards(3)))
            self.assertIs(done["is_in_order"], True, done)
        finally:
            (self.home / "work" / "form" / "ways.json").unlink()

    def test_remove_takes_out_only_the_named_card(self):
        self.mode("empty", "ko")
        self.run_list(self.plan(self.cards(3)))
        asked = self.call("form", "remove", "featured", "--entry", "Card 2")
        self.assertEqual(len(self.titles()), 3)
        gone = self.call("form", "remove", "featured", "--entry", "Card 2", "--confirm", asked["confirm_code"])
        self.assertTrue(gone["ok"], gone)
        self.assertEqual(self.titles(), ["Card 1", "Card 3"])
        self.assertEqual(self.call("form", "remove", "featured", "--entry", "Card", "--confirm",
                                   self.call("form", "remove", "featured", "--entry", "Card")["confirm_code"])["code"], "entry_not_found")


if __name__ == "__main__":
    unittest.main()

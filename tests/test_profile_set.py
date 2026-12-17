"""profile set: one command and one yes for the whole set, each item once, the rest goes on past a broken one (test site, en and ko)"""
import json
import unittest
import urllib.request

from fixture_case import FixtureCase
from png_fixture import write_plain_png


class SetCase(FixtureCase):
    SITE = "fixture_featured.py"

    def cards(self, count=3, first=1, **more):
        return [{"title": f"Card {n}", "description": f"What it does, {n}", "link": f"https://example.com/{n}", **more} for n in range(first, first + count)]

    def titles(self):
        return [card["title"] for card in json.loads(urllib.request.urlopen(self.base + "/__cards").read())]

    def plan(self, cards):
        planned = self.call("profile", "set", "--plan", "-", stdin=json.dumps({"cards": cards}))
        self.assertIn("confirm_code", planned, planned)
        return planned["confirm_code"]

    def run_set(self, code, *more):
        return self.call("profile", "set", "--confirm", code, *more)


class FeaturedSet(SetCase):
    def test_three_cards_stand_in_the_order_of_the_list(self):
        for modes in (["empty"], ["empty", "ko", "slow"], ["empty", "by_dialog"], ["empty", "pencil", "ko"], ["empty", "late_preview"],
                      ["empty", "late_list"], ["empty", "stay"], ["empty", "preview_second", "ko"]):
            with self.subTest(modes=modes):
                self.mode(*modes)
                code = self.plan(self.cards(description=f"For {modes}"))
                self.assertEqual(self.state(), [], "nothing is entered before the yes")
                done = self.run_set(code)
                self.assertTrue(done["ok"], done)
                self.assertTrue(done["is_in_order"], done)
                self.assertNotIn("screenshot", done)
                self.assertEqual(self.titles(), ["Card 1", "Card 2", "Card 3"])
                last = self.state()[-1]
                self.assertEqual((last["url"], last["description"], last["notify"]), ("https://example.com/1", f"For {modes}", False))
                again = self.run_set(code)
                self.assertTrue(again["ok"], again)
                self.assertEqual(len(self.state()), 3, "the same set is never entered twice")

    def test_without_an_open_form_no_box_of_the_page_is_named(self):
        self.mode("empty")
        opened = self.call("form", "open", "featured")
        self.assertEqual((opened["code"], opened["fields"], opened["title"]), ("form_not_open_yet", [], ""), opened)
        self.assertIn("Add a link", opened["buttons"])
        link = self.call("form", "press", "Add a link")
        self.assertEqual([field["label"] for field in link["fields"]], ["Paste or type a link to an article, file or video."], link)
        self.assertNotIn("screenshot", link)
        self.assertGreater(link["seconds"], 0)

    def test_seven_cards_with_pictures_go_in_with_one_command(self):
        self.mode("empty")
        picture = self.home / "card.png"
        write_plain_png(picture, 1200, 627)
        done = self.run_set(self.plan(self.cards(7, picture=str(picture))))
        self.assertTrue(done["ok"], done)
        self.assertEqual(self.titles(), [f"Card {n}" for n in range(1, 8)])
        self.assertGreater(min(row["picture"] for row in self.state()), 1000)
        self.assertLess(done["page_loads"], 8)
        self.assertEqual(len([row for row in done["done"] if row["seconds"] > 0]), 7, "every item says how long it took")

    def test_a_broken_item_in_the_middle_leaves_the_rest_done(self):
        self.mode("empty", "broken")
        code = self.plan(self.cards(5))
        done = self.run_set(code)
        self.assertEqual((done["ok"], done["code"], [row["n"] for row in done["not_done"]]), (False, "not_all_done", [3]), done)
        self.assertEqual((done["not_done"][0]["code"], done["not_done"][0]["tries"]), ("not_saved_yet", 2))
        self.assertEqual(done["not_done"][0]["complaints"], ["Please enter a valid title"])
        self.assertEqual(self.titles(), ["Card 1", "Card 2", "Card 4", "Card 5"])
        self.mode()
        rest = self.call("profile", "set", "--resume")
        self.assertTrue(rest["ok"], rest)
        self.assertEqual(sorted(self.titles()), [f"Card {n}" for n in range(1, 6)], "only the missing one was entered")
        self.assertFalse(rest["is_in_order"], "the late card stands first, and the answer says so")

    def test_an_item_refused_once_is_tried_again_by_itself(self):
        self.mode("empty", "broken_once")
        done = self.run_set(self.plan(self.cards(4)))
        self.assertTrue(done["ok"], done)
        self.assertEqual(self.titles(), [f"Card {n}" for n in range(1, 5)])

    def test_cards_that_are_there_are_left_alone(self):
        self.mode("empty")
        self.run_set(self.plan(self.cards(2, first=2)))
        done = self.run_set(self.plan(self.cards(3)))
        self.assertEqual([row["status"] for row in done["done"]], ["saved", "already_there", "already_there"], done)
        self.assertEqual(self.titles(), ["Card 1", "Card 2", "Card 3"])

    def test_cards_that_are_drawn_late_are_not_entered_again(self):
        self.mode("empty")
        self.run_set(self.plan(self.cards(2, description="Early")))
        self.mode("late_list")
        done = self.run_set(self.plan(self.cards(2, description="Late")))
        self.assertEqual([row["status"] for row in done["done"]], ["already_there", "already_there"], done)

    def test_only_the_newest_set_is_entered(self):
        self.mode("empty")
        picture = self.home / "changed.png"
        write_plain_png(picture, 1200, 627)
        older = self.plan(self.cards(1, picture=str(picture)))
        newer = self.plan(self.cards(2, picture=str(picture)))
        self.assertEqual(self.run_set(older)["code"], "confirm_mismatch")
        write_plain_png(picture, 1200, 627, (200, 10, 10))
        self.assertEqual(self.run_set(newer)["code"], "not_approved")
        self.assertEqual(self.state(), [])

    def test_unknown_labels_come_back_and_the_same_command_goes_on(self):
        self.mode("empty", "odd_labels")
        code = self.plan(self.cards(1, description="With other labels"))
        stopped = self.run_set(code)
        self.assertEqual((stopped["ok"], stopped["code"], stopped["not_done"][0]["missing"]), (False, "fields_unclear", ["title", "description", "url"]), stopped)
        self.assertIn("Where is it?", stopped["not_done"][0]["labels"])
        names = json.dumps({"featured": {"url": "Where is it?", "title": "What is it called"}})
        done = self.call("profile", "set", "--resume", "--names", names)
        self.assertTrue(done["ok"], done)
        self.assertEqual(self.titles(), ["Card 1"])

    def test_a_link_linkedin_cannot_load_is_named(self):
        self.mode("empty", "no_preview")
        done = self.run_set(self.plan(self.cards(1, description="Dead link")))
        self.assertEqual((done["ok"], done["not_done"][0]["code"]), (False, "link_not_loaded"), done)
        self.assertEqual(self.state(), [])

    def test_a_save_that_is_not_seen_is_not_repeated(self):
        self.mode("empty", "lost")
        code = self.plan(self.cards(1, description="Lost on the way"))
        self.assertEqual(self.run_set(code)["not_done"][0]["status"], "unknown")
        self.mode()
        self.assertEqual(self.run_set(code)["not_done"][0]["code"], "entry_unknown")
        self.assertEqual(len(self.state()), 1)
        done = self.run_set(code, "--retry", "1")
        self.assertTrue(done["ok"], done)
        self.assertEqual(self.titles(), ["Card 1"])

    def test_wrong_account_wrong_code_and_wrong_plan_save_nothing(self):
        self.mode("empty", "member_other")
        code = self.plan(self.cards(1, description="Another account"))
        self.assertEqual(self.run_set("00000000")["code"], "confirm_mismatch")
        self.assertEqual(self.run_set(code)["code"], "wrong_account")
        bad = self.call("profile", "set", "--plan", "-", stdin=json.dumps({"entries": [{"section": "featured", "values": {"title": "No link"}}]}))
        self.assertEqual((bad["code"], bad["problems"]), ("bad_plan", ["1: url is missing"]))
        self.assertEqual(self.state(), [])

    def test_the_side_where_new_cards_go_is_learned(self):
        self.mode("empty", "oldest_first")
        try:
            self.assertIs(self.run_set(self.plan(self.cards(2, description="First side")))["is_in_order"], False)
            self.mode("empty", "oldest_first")
            self.assertIs(self.run_set(self.plan(self.cards(3, description="Other side")))["is_in_order"], True)
        finally:
            (self.home / "work" / "form" / "ways.json").unlink()

    def test_remove_takes_out_only_the_named_card(self):
        self.mode("empty", "ko")
        self.run_set(self.plan(self.cards(3, description="To take out")))
        asked = self.call("form", "remove", "featured", "--entry", "Card 2")
        self.assertEqual(len(self.titles()), 3)
        gone = self.call("form", "remove", "featured", "--entry", "Card 2", "--confirm", asked["confirm_code"])
        self.assertTrue(gone["ok"], gone)
        self.assertEqual(self.titles(), ["Card 1", "Card 3"])
        self.assertEqual(self.call("form", "remove", "featured", "--entry", "Card", "--confirm",
                                   self.call("form", "remove", "featured", "--entry", "Card")["confirm_code"])["code"], "entry_not_found")


class ChangedCards(SetCase):
    """Cards that are there get a new title, description or picture: one plan, one yes, one look at the end"""

    def change(self, rows, *more):
        planned = self.call("profile", "set", "--plan", "-", stdin=json.dumps({"entries": [{"section": "featured", **row} for row in rows]}))
        self.assertIn("confirm_code", planned, planned)
        return self.run_set(planned["confirm_code"], *more)

    def cards_now(self):
        return json.loads(urllib.request.urlopen(self.base + "/__cards").read())

    def test_five_titles_in_one_go_and_back_again(self):
        for modes in (["empty"], ["empty", "ko", "stay"]):
            with self.subTest(modes=modes):
                self.mode(*modes)
                self.run_set(self.plan(self.cards(6, description=f"Long {modes}")))
                count = len(self.state())
                done = self.change([{"change": f"Card {n}", "values": {"title": f"C{n}"}} for n in range(1, 6)])
                self.assertTrue(done["ok"], done)
                self.assertEqual(self.titles(), ["C1", "C2", "C3", "C4", "C5", "Card 6"])
                self.assertEqual(len(self.state()), count + 5, "the sixth card was not touched")
                self.assertEqual({card["description"] for card in self.cards_now()}, {f"Long {modes}"}, "what was not named stays")
                back = self.call("profile", "set", "--undo")
                self.assertTrue(self.run_set(back["confirm_code"])["ok"])
                self.assertEqual(self.titles(), [f"Card {n}" for n in range(1, 7)])

    def test_description_and_picture_and_a_new_card_in_one_set(self):
        self.mode("empty")
        self.run_set(self.plan(self.cards(2, description="Old text")))
        picture = self.home / "new.png"
        write_plain_png(picture, 1200, 627)
        done = self.change([{"change": "Card 2", "values": {"description": "New text", "image": str(picture)}},
                            {"values": {"title": "Card 0", "url": "https://example.com/0"}}])
        self.assertTrue(done["ok"], done)
        self.assertEqual([(card["title"], card["description"]) for card in self.cards_now()][1:], [("Card 1", "Old text"), ("Card 2", "New text")])
        self.assertEqual(self.titles()[0], "Card 0")
        self.assertGreater([row for row in self.state() if row["kind"] == "change"][0]["picture"], 1000)

    def test_a_card_that_is_not_there_is_named_and_the_others_go_on(self):
        self.mode("empty")
        self.run_set(self.plan(self.cards(2, description="For a missing one")))
        done = self.change([{"change": "Card 9", "values": {"title": "X"}}, {"change": "Card 1", "values": {"title": "First"}}])
        self.assertEqual((done["not_done"][0]["n"], done["not_done"][0]["code"], self.titles()), (1, "entry_not_found", ["First", "Card 2"]), done)

    def test_a_changed_link_is_refused_before_the_yes(self):
        bad = self.call("profile", "set", "--plan", "-", stdin=json.dumps({"entries": [{"section": "featured", "change": "Card 1", "values": {"url": "https://example.com"}}]}))
        self.assertEqual(bad["code"], "bad_plan")


if __name__ == "__main__":
    unittest.main()

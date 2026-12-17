"""Banner: put in, show, one yes, save, see it on the profile, take it back (test site, English and Korean)"""
import json
import unittest

from fixture_case import FixtureCase
from png_fixture import write_plain_png


class BannerForm(FixtureCase):
    SITE = "fixture_banner.py"

    def setUp(self):
        self.mode()
        self.picture = self.home / "new-banner.png"
        write_plain_png(self.picture, 1584, 396, (180, 60, 40))

    def put_in(self, *modes):
        self.mode(*modes)
        return self.call("form", "open", "banner", "--file", str(self.picture))

    def saved(self):
        return len(self.state())

    def test_one_yes_puts_the_banner_on_the_profile(self):
        for modes in ([], ["ko"], ["two_step"], ["ko", "two_step", "hidden_input"], ["shadow"], ["no_banner"], ["real_path"],
                      ["real_path", "ko", "first_window_back"]):
            with self.subTest(modes=modes):
                before = self.saved()
                opened = self.put_in(*modes)
                self.assertIn("confirm_code", opened, opened)
                self.assertEqual(opened["preview"][0]["field"], "file")
                self.assertEqual(self.saved(), before, "nothing is saved before the yes")
                done = self.call("form", "save", "--confirm", opened["confirm_code"])
                self.assertEqual(done["code"], "ok", done)
                self.assertIn("banner", done["proof"])
                self.assertEqual(self.saved(), before + 1)
                self.assertEqual(self.state()[-1]["bytes"], self.picture.stat().st_size)
                self.assertEqual(self.call("form", "save", "--confirm", opened["confirm_code"])["code"], "not_ready", "never saved twice")
                self.assertEqual(self.saved(), before + 1)

    def test_the_set_command_enters_it_once_and_keeps_the_old_one(self):
        self.mode("real_path", "first_window_back")
        before = self.saved()
        asked = self.call("profile", "set", "--plan", "-", stdin=json.dumps({"banner": {"image": str(self.picture)}}))
        done = self.call("profile", "set", "--confirm", asked["confirm_code"])
        self.assertTrue(done["ok"], done)
        self.assertEqual((done["done"][0]["item"], self.saved()), ("Banner", before + 1))
        again = self.call("profile", "set", "--plan", "-", stdin=json.dumps({"entries": [{"section": "banner", "values": {"image": str(self.picture)}, "action": "again"}]}))
        there = self.call("profile", "set", "--confirm", again["confirm_code"])
        self.assertEqual((there["done"][0]["status"], self.saved()), ("already_there", before + 1), there)
        self.mode()
        self.assertIn("confirm_code", self.call("form", "undo"))

    def test_undo_puts_the_old_banner_back_after_its_own_yes(self):
        first = self.put_in()
        self.call("form", "save", "--confirm", first["confirm_code"])
        write_plain_png(self.picture, 1584, 396, (10, 120, 90))
        second = self.put_in()
        self.assertTrue(second["can_undo"])
        self.call("form", "save", "--confirm", second["confirm_code"])
        count, earlier = self.saved(), self.state()[-2]["bytes"]
        back = self.call("form", "undo")
        self.assertIn("confirm_code", back, back)
        self.assertEqual(self.saved(), count, "undo waits for its own yes")
        self.assertEqual(self.call("form", "save", "--confirm", back["confirm_code"])["code"], "ok")
        self.assertEqual(self.state()[-1]["bytes"], earlier)

    def test_unknown_labels_go_back_to_the_agent(self):
        opened = self.put_in("odd_labels", "hidden_input")
        self.assertTrue(opened["ok"], opened)
        self.assertIn("file_problem", opened)
        self.assertIn("Swap it", opened["buttons"])
        further = self.call("form", "press", "Swap it")
        self.assertIn("From this computer", further["buttons"], further)
        taken = self.call("form", "press", "From this computer", "--file", str(self.picture))
        self.assertEqual(taken["save_button"], "Save changes", taken)
        filled = self.call("form", "fill", "--values", "-", stdin="{}")
        self.assertIn("confirm_code", filled, filled)
        self.assertEqual(self.call("form", "save", "--confirm", filled["confirm_code"])["code"], "ok")

    def test_nothing_is_saved_without_the_right_yes_account_or_proof(self):
        before = self.saved()
        opened = self.put_in()
        self.assertEqual(self.call("form", "save", "--confirm", "00000000")["code"], "confirm_mismatch")
        self.assertEqual(self.call("form", "press", "Delete photo")["code"], "not_pressed")
        self.assertEqual(self.call("form", "press", "Save changes")["code"], "needs_yes")
        self.assertEqual(self.put_in("member_other")["code"], "wrong_account")
        self.assertEqual(self.call("form", "save", "--confirm", opened["confirm_code"])["code"], "page_changed")
        refused = self.put_in("refuse")
        answer = self.call("form", "save", "--confirm", refused["confirm_code"])
        self.assertEqual((answer["code"], answer["complaints"]), ("not_saved_yet", ["This image could not be processed"]), answer)
        self.assertEqual(self.saved(), before)

    def test_a_save_that_cannot_be_seen_is_not_repeated(self):
        opened = self.put_in("stuck")
        answer = self.call("form", "save", "--confirm", opened["confirm_code"])
        self.assertEqual(answer["code"], "result_unknown", answer)
        self.assertEqual(self.call("form", "save", "--confirm", opened["confirm_code"])["code"], "not_ready")

    def test_a_wrong_file_is_refused_before_the_site_is_opened(self):
        wrong = self.home / "note.txt"
        wrong.write_text("x", encoding="utf-8")
        self.assertEqual(self.call("form", "open", "banner", "--file", str(wrong))["code"], "bad_input")
        self.assertEqual(self.call("form", "open", "banner", "--file", str(self.home / "missing.png"))["code"], "bad_input")


if __name__ == "__main__":
    unittest.main()

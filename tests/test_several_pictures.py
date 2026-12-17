"""a post with four pictures: one preview, one code, one press; order and count are read back"""
import json
import unittest
from pathlib import Path

from fixture_case import FixtureCase


class SeveralPicturesTest(FixtureCase):
    def pictures(self, count=4):
        files = []
        for number in range(count):  # 내용이 서로 다른 그림 (지문으로 순서 확인)
            path = self.home / f"shot{number}.png"
            path.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes([number]) * 64)
            files.append(str(path))
        return files

    def test_four_pictures_published_once_in_order(self):
        self.mode()
        files = self.pictures()
        draft = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "Four screens", "images": files}))
        self.assertIn("picture 4: shot3.png", draft["preview"])
        swapped = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "Four screens", "images": files[::-1]}))
        self.assertNotEqual(draft["confirm_code"], swapped["confirm_code"])
        filled = self.call("fill", draft["draft"])
        self.assertEqual((filled["pictures"], filled["picture_order"]), (4, "same"), filled)
        done = self.call("submit", draft["draft"], "--confirm", filled["confirm_code"])
        self.assertEqual((done["ok"], done["picture"]), (True, "seen"), done)
        self.assertIn("urn:li:activity:", done["post_url"])
        posts = [row for row in self.state() if row["kind"] == "post" and row["text"] == "Four screens"]
        self.assertEqual((len(posts), posts[0]["file"]), (1, 4))

    def test_another_order_on_the_page_stops_before_publishing(self):
        self.mode("reversed")
        before = len(self.state())
        draft = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "Four screens again", "images": self.pictures()}))
        self.assertEqual(self.call("fill", draft["draft"])["code"], "picture_order")
        self.assertEqual(len(self.state()), before)
        both = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "x", "image": self.pictures()[0], "images": self.pictures()}))
        self.assertFalse(both["ok"], both)

    def test_numbers_from_the_sheet_become_the_picture_list(self):
        self.mode()
        files = self.pictures()
        sheet = self.call("photos", *files)
        self.assertTrue(Path(sheet["picture"]).is_file(), sheet)
        self.assertEqual(sheet["list"]["3"], str(Path(files[2]).resolve()))
        draft = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "Picked", "pick": "3,1"}))
        self.assertIn("picture 1: shot2.png", draft["preview"])
        self.assertIn("picture 2: shot0.png", draft["preview"])
        for wrong in ("5", "1,1", "0", "a"):
            self.assertFalse(self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "x", "pick": wrong}))["ok"], wrong)
        Path(files[0]).write_bytes(b"\x89PNG changed")
        self.assertFalse(self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "x", "pick": "1"}))["ok"])

    def test_eleven_pictures_then_one_exchanged_after_filling(self):
        self.mode("grid")  # 네 장만 보이고 나머지는 +N
        files = self.pictures(12)
        draft = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "Eleven", "images": files[:11]}))
        self.assertEqual(self.call("fill", draft["draft"])["pictures"], 11)
        again = self.call("fill", draft["draft"], "--images", *files[1:12])
        self.assertEqual((again["ok"], again["pictures"]), (True, 11), again)
        self.assertIn("picture 11: shot11.png", again["preview"])
        self.assertNotEqual(again["draft"], draft["draft"])
        self.assertNotIn(draft["draft"], json.dumps(self.call("drafts")))
        done = self.call("submit", again["draft"], "--confirm", again["confirm_code"])
        self.assertTrue(done["ok"], done)
        self.assertEqual([row["file"] for row in self.state() if row["kind"] == "post" and row["text"] == "Eleven"], [11])


if __name__ == "__main__":
    unittest.main()

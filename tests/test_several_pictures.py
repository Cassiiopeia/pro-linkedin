"""a post with four pictures: one preview, one code, one press; order and count are read back"""
import json
import unittest
from pathlib import Path

from fixture_case import FixtureCase


class SeveralPicturesTest(FixtureCase):
    def pictures(self):
        files = []
        for number in range(4):  # 내용이 서로 다른 그림 (지문으로 순서 확인)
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
        posts = [row for row in self.state() if row["kind"] == "post"]
        self.assertEqual((len(posts), posts[0]["file"]), (1, 4))

    def test_another_order_on_the_page_stops_before_publishing(self):
        self.mode("reversed")
        before = len(self.state())
        draft = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "Four screens again", "images": self.pictures()}))
        self.assertEqual(self.call("fill", draft["draft"])["code"], "picture_order")
        self.assertEqual(len(self.state()), before)
        both = self.call("prepare", "post", "--input", "-", stdin=json.dumps({"text": "x", "image": self.pictures()[0], "images": self.pictures()}))
        self.assertFalse(both["ok"], both)


if __name__ == "__main__":
    unittest.main()

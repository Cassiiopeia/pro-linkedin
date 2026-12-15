"""Add, read back and delete by id on the Korean form texts of the real site (fixture markup)"""
import unittest

from fixture_case import FixtureCase


class KoreanForms(FixtureCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.mode("ko")

    def kinds(self):
        return [entry["kind"] for entry in self.state()]

    def test_1_education_is_added_with_the_network_switch_off(self):
        done = self.publish("education-add", {"school": "Test School", "degree": "BSc", "start_year": "2018", "end_year": "2022"})
        self.assertTrue(done.get("summary", "").startswith("done"), done)
        saved = [entry for entry in self.state() if entry["kind"] == "education"][-1]
        self.assertIs(saved["notify"], False)

    def test_2_each_section_deletes_only_the_named_entry(self):
        self.publish("award-add", {"title": "Keep Award"})
        self.publish("award-add", {"title": "Drop Award", "month": "12", "year": "2026"})
        self.publish("cert-add", {"name": "Drop Certificate", "organization": "Org"})
        rows = {kind: self.call("read", what)["entries"] for kind, what in
                (("honors", "honors"), ("education", "education"))}
        drop_award = next(row["id"] for row in rows["honors"] if "Drop Award" in row["text"])
        before = len(self.state())
        wrong_name = self.publish("award-delete", {"id": drop_award, "title": "Keep Award"})
        self.assertEqual(wrong_name["code"], "entry_mismatch", wrong_name)
        self.assertEqual(len(self.state()), before)
        done = self.publish("award-delete", {"id": drop_award, "title": "Drop Award"})
        self.assertTrue(done.get("summary", "").startswith("done"), done)
        self.assertEqual([r["text"].split(" | ")[0] for r in self.call("read", "honors")["entries"]], ["Keep Award"])
        cert_id = next(row["id"] for row in self.call("read", "certifications")["entries"] if "Drop Certificate" in row["text"])
        self.assertTrue(self.publish("cert-delete", {"id": cert_id, "name": "Drop Certificate"}).get("summary", "").startswith("done"))
        school_id = next(row["id"] for row in self.call("read", "education")["entries"] if "Test School" in row["text"])
        deleted = self.publish("education-delete", {"id": school_id, "school": "Test School"})
        self.assertTrue(deleted.get("summary", "").startswith("done"), deleted)
        self.assertEqual(self.call("read", "certifications")["entries"], [])
        self.assertEqual(self.call("read", "education")["entries"], [])


if __name__ == "__main__":
    unittest.main()

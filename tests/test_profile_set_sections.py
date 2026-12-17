"""profile set over the list sections: every value in its own field, dates that share one label, ten skills, one title at two companies"""
import json
import unittest

from fixture_case import FixtureCase

ENTRIES = [
    {"section": "experience", "values": {"title": "Developer", "company": "Example Works", "start_date": "2024-03", "end_date": "2025-11", "employment_type": "Full-time", "bullets": ["Built a stock tool", "Cut waiting by half"]}},
    {"section": "experience", "values": {"title": "Developer", "company": "Sample Lab", "start_year": "2026", "start_month": "1", "description": "Builds search"}},
    {"section": "projects", "values": {"name": "Stock Finder", "description": "Finds parts", "start_date": "2025-02", "end_date": "2025-06"}},
    {"section": "education", "values": {"school": "Example University", "degree": "Bachelor", "field_of_study": "Biology", "start_year": "2017", "end_year": "2023"}},
    {"section": "certificates", "values": {"name": "Data Basics", "organization": "Example Board", "month": "5", "year": "2024", "expiry_month": "6", "expiry_year": "2027", "url": "https://example.com/c"}},
    {"section": "awards", "values": {"title": "Best Demo", "issuer": "Example Fair", "month": "11", "year": "2026", "description": "First of 40 teams"}}]
SKILLS = ["Python", "SQL", "Java", "Git", "Docker", "Linux", "Kotlin", "Swift", "Redis", "Figma"]


class SetOfSections(FixtureCase):
    SITE = "fixture_sections.py"

    def enter(self, entries, *more):
        planned = self.call("profile", "set", "--plan", "-", stdin=json.dumps({"entries": entries}))
        self.assertIn("confirm_code", planned, planned)
        return self.call("profile", "set", "--confirm", planned["confirm_code"], *more)

    def saved(self, section):
        return [row for row in self.state() if row["section"] == section]

    def test_every_value_stands_in_its_own_field(self):
        for modes in (["empty"], ["empty", "ko", "slow_fields"], ["empty", "no_buttons"], ["empty", "no_addresses", "next_window"]):
            with self.subTest(modes=modes):
                self.mode(*modes)
                march, november = ("3월", "11월") if "ko" in modes else ("March", "November")
                done = self.enter([*ENTRIES, {"section": "skills", "values": {"name": f"Skill {'-'.join(modes)}"}}])
                self.assertTrue(done["ok"], done)
                past, now = self.saved("experience")
                self.assertEqual((past["title"], past["company"], past["start_month"], past["start_year"], past["end_month"], past["end_year"], past["is_current"]),
                                 ("Developer", "Example Works", march, "2024", november, "2025", False))
                self.assertEqual(past["description"], "Built a stock tool\nCut waiting by half")
                self.assertEqual((now["company"], now["start_year"], now["is_current"], now["notify"], now["ends"]), ("Sample Lab", "2026", True, False, False))
                project, school, proof, award = (self.saved(name)[0] for name in ("projects", "education", "certificates", "awards"))
                self.assertEqual((project["start_year"], project["end_year"], school["start_year"], school["end_year"]), ("2025", "2025", "2017", "2023"))
                self.assertEqual((proof["organization"], proof["year"], proof["expiry_year"], award["issuer"], award["year"]), ("Example Board", "2024", "2027", "Example Fair", "2026"))
                again = self.enter(ENTRIES)
                self.assertEqual({row["status"] for row in again["done"]}, {"already_there"}, again)

    def test_ten_skills_go_in_with_one_command(self):
        self.mode("empty")
        done = self.enter([{"section": "skills", "values": {"name": name}} for name in SKILLS])
        self.assertTrue(done["ok"], done)
        self.assertEqual([row["name"] for row in self.saved("skills")], SKILLS)
        self.assertLess(done["page_loads"], 6)

    def test_a_refused_entry_does_not_stop_the_other_sections(self):
        self.mode("empty", "refuse_two")
        done = self.enter([*ENTRIES[:3], {"section": "skills", "values": {"name": "Python"}}])
        self.assertEqual(([row["n"] for row in done["not_done"]], done["not_done"][0]["complaints"]), ([2], ["Please check this entry"]), done)
        self.mode()
        self.assertTrue(self.call("profile", "set", "--resume")["ok"])
        self.assertEqual(len(self.state()), 4)

    def test_a_plan_that_cannot_be_entered_says_why(self):
        bad = self.call("profile", "set", "--plan", "-", stdin=json.dumps({"entries": [{"section": "projects", "values": {"name": "A", "url": "https://example.com"}},
                                                                                        {"section": "experience", "values": {"title": "B"}}, {"section": "hobbies", "values": {}}]}))
        self.assertEqual(bad["code"], "bad_plan")
        self.assertEqual([text.split(":")[0] for text in bad["problems"]], ["1", "2", "3"], bad)


if __name__ == "__main__":
    unittest.main()

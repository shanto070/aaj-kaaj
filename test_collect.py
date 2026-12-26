import datetime as dt, unittest
import collect as c

TODAY = dt.date(2026, 12, 26)


class Words(unittest.TestCase):
    def test_category(self):
        for title, want in {"Junior QA Engineer": "qa", "Data Analyst": "data", "Senior Platform Engineer, Infrastructure": "it", "Motion Designer": "design",
                            "Software Engineer Trainee": "software", "AI Systems Engineer": "software", "Accountant": "finance", "Credit Collections Lead": "finance",
                            "Business Development Executive": "marketing", "Customer Success Associate": "support", "HR Manager": "office", "Pilot": "other",
                            "Product Manager (Game)": "product", "Senior Product Marketing Manager": "marketing", "DevSecOps Engineer": "it",
                            "Senior Business Analyst": "data", "Junior Photo Retouching Expert": "design", "Content Writer (Intern)": "marketing",
                            "Blockchain Engineer - Bangladesh (Remote)": "software", "Team Leader (Non-Voice)": "support", "Lead Generation Specialist": "marketing"}.items():
            self.assertEqual(c.category(title), want, title)

    def test_fresher(self):
        self.assertTrue(c.is_fresher("AI-Assisted Software Developer Intern"))
        self.assertTrue(c.is_fresher("Associate, Operations", "Entry-level"))
        self.assertFalse(c.is_fresher("Internal Auditor"))
        self.assertFalse(c.is_fresher("Junior Team Lead"))

    def test_day_uses_dhaka_time(self):
        self.assertEqual(c.day("2026-12-25T20:00:00+00:00"), "2026-12-26")
        self.assertEqual(c.day(1794564239784), c.day(1794564239))
        self.assertIsNone(c.day("soon"))

    def test_salary(self):
        self.assertEqual(c.salary(60000, 80000, "USD", "annual"), "USD 60,000 to 80,000 a year")
        self.assertEqual(c.salary(20, 20, "USD", "hourly"), "USD 20 an hour")
        self.assertEqual(c.salary(None, None, "USD", "annual"), "")


class Sources(unittest.TestCase):
    def test_himalayas_stops_at_old_pages(self):
        now = int(dt.datetime(2026, 12, 25, 12, tzinfo=dt.timezone.utc).timestamp())
        row = dict(title="Associate &amp; Operations", companyName="Quantanite", seniority=["Entry-level"], locationRestrictions=[{"name": "Bangladesh"}],
                   employmentType="Full Time", pubDate=now, expiryDate=now + 9e6, applicationLink="https://himalayas.app/a", guid="a")
        pages = [[row, dict(row, guid="b", expiryDate=now - 9e6)], [dict(row, guid="c", pubDate=now - 40 * 86400)], [dict(row, guid="d")]]
        calls = []
        got = c.himalayas(TODAY, lambda u: (calls.append(u), {"jobs": pages[len(calls) - 1]})[1])
        self.assertEqual([j["id"] for j in got], ["him:a"])
        self.assertEqual(len(calls), 2)
        self.assertEqual((got[0]["title"], got[0]["place"], got[0]["fresher"], got[0]["remote"]), ("Associate & Operations", "Bangladesh", True, True))

    def test_himalayas_worldwide(self):
        now = int(dt.datetime(2026, 12, 25, 12, tzinfo=dt.timezone.utc).timestamp())
        row = dict(title="Solution Architect - Remote from EU", companyName="A", locationRestrictions=[], pubDate=now, applicationLink="u", guid="a")
        pages = [[row, dict(row, title="Staff Analytics Engineer", guid="b")], []]
        got = c.himalayas(TODAY, lambda u: {"jobs": pages.pop(0)})
        self.assertEqual([(j["id"], j["place"]) for j in got], [("him:b", "Worldwide")])

    def test_boards_keep_only_bangladesh(self):
        lever = [dict(id="1", text="Analyst", categories={"location": "Dhaka", "commitment": "Full-time"}, hostedUrl="u1", createdAt=1794564239784),
                 dict(id="2", text="Analyst", categories={"location": "Minneapolis"}, hostedUrl="u2", createdAt=1794564239784)]
        got = c.board({"system": "lever", "slug": "x", "company": "X"}, lambda u: lever)
        self.assertEqual([j["url"] for j in got], ["u1"])

    def test_manatal_pages_and_blank_places(self):
        def page(u):
            if "page=2" in u:
                return {"next": None, "results": [dict(hash="C", position_name="Join Talvette's Network", location_display="Dhaka, Bangladesh")]}
            return {"next": u + "?page=2", "results": [dict(hash="A", position_name="Visualizer", location_display=""), dict(hash="B", position_name="Clerk", location_display="Melle, Germany")]}
        self.assertEqual([j["title"] for j in c.board({"system": "manatal", "slug": "x", "company": "X", "home": True}, page)], ["Visualizer"])
        self.assertEqual(c.board({"system": "manatal", "slug": "x", "company": "X"}, page), [])


class Merge(unittest.TestCase):
    def test_first_day_repeats_and_old_posts(self):
        a = c.job("a", "Tester", "X", "Dhaka", "u", "X")
        b = c.job("b", "Tester", "X", "Dhaka", "u", "X")
        old = c.job("c", "Coder", "Y", "", "u", "Jobicy", "2026-12-01", remote=True)
        seen = {}
        self.assertEqual([(j["id"], j["first"]) for j in c.merge([a, b, old], seen, TODAY)], [("a", "")])
        new = c.job("n", "Writer", "X", "Dhaka", "u", "X")
        got = c.merge([dict(a), new], seen, TODAY + dt.timedelta(days=1))
        self.assertEqual([(j["id"], j["first"]) for j in got], [("n", "2026-12-27"), ("a", "")])
        c.merge([], seen, TODAY + dt.timedelta(days=200))
        self.assertEqual(seen, {})


if __name__ == "__main__":
    unittest.main()

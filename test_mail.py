import contextlib, datetime as dt, io, json, os, pathlib, unittest
from unittest import mock
import collect as c, mail

DAY = dt.date(2026, 12, 26)


def job(title, company="X", remote=False, first="2026-12-26"):
    return {**c.job(title, title, company, "Dhaka", "https://x.test/?a=1&b=2", company, None, remote=remote), "first": first}


class Mail(unittest.TestCase):
    jobs = [job("Accountant"), job("Python Developer"), job("Junior QA Engineer"), job("QA Lead", first="2026-12-20"), job("Driver", "Pathao"), job("Data Analyst", remote=True)]

    def test_picks(self):
        t = lambda **s: [j["title"] for j in mail.picks(self.jobs, s, "2026-12-26")]
        self.assertEqual(t(words=["python"], cats=["software", "qa"]), ["Python Developer", "Junior QA Engineer"])
        self.assertEqual(t(cats=["software", "qa"], fresher=True), ["Junior QA Engineer"])
        self.assertEqual(t(companies=["pathao"]), ["Driver"])
        self.assertEqual(t(cats=["data"], where="office"), [])
        self.assertEqual(t(words=["cobol"]), [])

    def test_letter(self):
        s = {"name": "Rima <b>", "email": "r@x.test", "until": "2026-12-28"}
        m = mail.write(s, self.jobs[:2], DAY, [])
        plain, page = (p.get_content() for p in m.iter_parts())
        self.assertIn("২টি নতুন চাকরি", m["Subject"])
        self.assertIn("https://x.test/?a=1&b=2", plain)
        self.assertIn("২ দিন পরে", plain)
        self.assertIn("Rima &lt;b&gt;", page)
        self.assertIn("আসেনি", mail.write(s, [], DAY, [])["Subject"])

    def test_weekly(self):
        rows = {"2026-12-26": {"qa": "9", "data": "4"}, "2026-12-19": {"qa": "5", "data": "4"}}
        self.assertEqual(mail.weekly(rows, DAY), ["টেস্টিং: ৪টি বেড়েছে"])
        self.assertEqual(mail.weekly(rows, dt.date(2026, 12, 27)), [])

    def test_run_skips_ended_plans_and_prints_no_address(self):
        people = [{"email": "a@x.test", "until": "2026-12-25", "cats": ["qa"]}, {"email": "b@x.test", "until": "2027-12-25", "cats": ["qa"]}, {"email": "broken@x.test"}]
        files = {"jobs.json": json.dumps({"day": "2026-12-26", "jobs": self.jobs}), "history.csv": "day,qa\n2026-12-26,3\n"}
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for k, v in files.items():
                (pathlib.Path(d) / k).write_text(v, "utf-8")
            out = io.StringIO()
            env = {"MAIL_USER": "me@x.test", "MAIL_PASS": "p", "SUBSCRIBERS": json.dumps(people)}
            with mock.patch.object(mail, "HERE", pathlib.Path(d)), mock.patch.dict(os.environ, env), mock.patch("smtplib.SMTP_SSL") as box, contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit):
                    mail.main()
        sent = box.return_value.__enter__.return_value.send_message.call_args_list
        self.assertEqual([a.args[0]["To"] for a in sent], ["b@x.test"])
        self.assertNotIn("@", out.getvalue())

    def test_off_without_secrets(self):
        with mock.patch.dict(os.environ, {"SUBSCRIBERS": ""}), contextlib.redirect_stdout(io.StringIO()) as out:
            mail.main()
        self.assertIn("off", out.getvalue())


if __name__ == "__main__":
    unittest.main()

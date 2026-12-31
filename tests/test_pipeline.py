import json
import csv
import tempfile
import unittest
from pathlib import Path

from jobmarket.clean import (boilerplate, categorise, clean_company, find_cities, find_experience,
                             find_level, find_skills, to_lines)
from jobmarket.database import connect, save_day
from jobmarket.export import export_csv
from jobmarket.page import build_page

LEVER = {"source": "lever", "slug": "acme", "name": "Acme"}


def job(id, title="Data Engineer", city="Pune", text="3+ years of experience with Python"):
    return {"id": id, "text": title, "categories": {"location": city}, "hostedUrl": f"https://x/{id}",
            "createdAt": 1796910160012, "description": f"<p>{text}</p>", "workplaceType": "hybrid"}


def fetched(*jobs, status="ok"):
    return {"lever:acme": {"status": status, "error": None, "total": len(jobs), "jobs": list(jobs)}}


class CleanTest(unittest.TestCase):
    def test_cities(self):
        self.assertEqual(find_cities(["Bangalore, India"]), ["Bengaluru"])
        self.assertEqual(find_cities(["Gurgaon / Noida"]), ["Gurugram", "Noida"])
        self.assertEqual(find_cities(["Remote - India"]), ["India (city not stated)"])
        self.assertEqual(find_cities(["Indianapolis, Indiana", ""]), [])

    def test_html(self):
        self.assertEqual(to_lines("&lt;p&gt;A &amp;amp; B&lt;/p&gt;&lt;li&gt;C&lt;/li&gt;"), ["A & B", "C"])

    def test_category(self):
        for title, want in {
            "Senior Data Engineer": "Data Engineering",
            "Data Analyst- Finance": "Data Analytics & BI",
            "Technical Support Engineer II": "IT Support & ITSM",
            "Software Development Engineer in Test": "QA & Testing",
            "Staff DevSecOps Engineer": "Security",
            "Site Reliability Engineer": "DevOps, Cloud & SRE",
            "Senior AI Engineer, Agentic AI for Finance": "AI & Data Science",
            "Software Engineer II": "Software Engineering",
            "Manager, Engineering": "Software Engineering",
            "Product Management - AI Payments": "Non-IT",
            "Area Collection Manager - Lending Collections (Frontend)": "Non-IT",
            "Customer Support Associate": "Non-IT",
            "Senior Sales Engineer": "Non-IT",
            "Tech Recruiter": "Non-IT",
        }.items():
            with self.subTest(title):
                self.assertEqual(categorise(title), (want, int(want != "Non-IT")))

    def test_experience(self):
        for line, want in {
            "5-8 years of experience in Java": (5, 8),
            "Experience: 3 to 6 yrs": (3, 6),
            "5+ years in security operations": (5, None),
            "For over 20 years, Acme has helped people get experience": (None, None),
            "The recession of 2007 was 10 years of experience": (None, None),
            "2.5 years of experience": (2, None),
        }.items():
            with self.subTest(line):
                self.assertEqual(find_experience("Engineer", [line]), want)
        self.assertEqual(find_experience("X", ["2+ years experience in Go", "6+ years overall experience"]), (6, None))
        self.assertEqual(find_experience("Analyst | Exp : 4 -6 yrs", ["9+ years of experience"]), (4, 6))

    def test_level(self):
        self.assertEqual(find_level("Engineering Intern", None), "Fresher / Intern")
        self.assertEqual(find_level("Engineer", 0), "Fresher / Intern")
        self.assertEqual(find_level("Engineer", 5), "Mid (3-5 yrs)")
        self.assertEqual(find_level("Staff Engineer", None), "Senior (from title)")
        self.assertEqual(find_level("Internal Tools Engineer", None), "Not stated")

    def test_skills(self):
        self.assertEqual(find_skills("JavaScript only"), ["JavaScript"])
        self.assertEqual(find_skills("Python, Go, and R or Java"), ["Python", "Java", "Go"])
        self.assertEqual(find_skills("our go-to-market team will Go to Pune; you Excel at R&D"), [])
        self.assertEqual(find_skills("(Python, R, SQL), Advanced Excel"), ["Python", "R", "SQL", "Excel"])
        self.assertEqual(find_skills("React Native app"), ["React Native"])
        self.assertEqual(find_skills("Okta and AWS", ignore=["Okta"]), ["AWS"])

    def test_boilerplate(self):
        posts = [{"title": f"T{i}", "lines": ["We love AWS", f"Need {i}"]} for i in range(5)]
        self.assertEqual(boilerplate(posts), {"We love AWS"})
        self.assertEqual(boilerplate(posts[:4]), set())

    def test_same_role_in_two_cities_is_one_role(self):
        a, b, c = clean_company(LEVER, [job("1"), job("2", city="Mumbai"), job("3", text="other")])
        self.assertEqual(a["role_id"], b["role_id"])
        self.assertNotEqual(a["role_id"], c["role_id"])


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)

    def save(self, day, raw):
        save_day(self.db, day, [LEVER], raw)

    def closed(self):
        return dict(self.db.execute("SELECT job_id, closed_on FROM jobs"))

    def test_history(self):
        self.save("2026-01-01", fetched(job("1"), job("2")))
        self.save("2026-01-02", fetched(job("1")))
        self.assertEqual(self.closed(), {"lever:acme:1": None, "lever:acme:2": "2026-01-02"})
        self.save("2026-01-03", fetched(job("1"), job("2")))  # job 2 is back
        self.assertEqual(set(self.closed().values()), {None})
        self.assertEqual(self.db.execute("SELECT MIN(first_seen), MAX(last_seen) FROM jobs").fetchone(),
                         ("2026-01-01", "2026-01-03"))
        self.assertEqual(self.db.execute("SELECT day, roles FROM v_daily_trend ORDER BY day").fetchall(),
                         [("2026-01-01", 1), ("2026-01-02", 1), ("2026-01-03", 1)])

    def test_failed_or_empty_fetch_closes_nothing(self):
        self.save("2026-01-01", fetched(job("1")))
        self.save("2026-01-02", fetched(status="failed"))
        self.save("2026-01-03", fetched(status="empty"))
        self.assertEqual(self.closed(), {"lever:acme:1": None})

    def test_export_has_one_row_per_open_it_role(self):
        self.save("2026-12-31", fetched(job("1"), job("2", city="Mumbai"), job("3", title="Tech Recruiter"),
                                        job("4", title="Data Analyst")))
        self.save("2027-01-01", fetched(job("1"), job("2", city="Mumbai"), job("3", title="Tech Recruiter")))
        with tempfile.TemporaryDirectory() as tmp:
            export_csv(self.db, Path(tmp))
            files = {}
            for path in Path(tmp).iterdir():
                with open(path, encoding="utf-8-sig", newline="") as f:
                    files[path.stem] = list(csv.DictReader(f))
        self.assertEqual([(r["title"], r["level"], r["level_order"]) for r in files["jobs"]],
                         [("Data Engineer", "Mid (3-5 yrs)", "3")])
        self.assertEqual(sorted(r["city"] for r in files["job_cities"]), ["Mumbai", "Pune"])
        self.assertEqual([r["skill"] for r in files["job_skills"]], ["Python"])
        self.assertEqual([(r["day"], r["open_roles"]) for r in files["daily_trend"]],
                         [("2026-12-31", "1"), ("2026-12-31", "1"), ("2027-01-01", "1")])

    def test_page_has_open_it_roles_and_safe_titles(self):
        title = "Data Engineer </script><b>"
        self.save("2026-12-31", fetched(job("1", title=title), job("2", title="Tech Recruiter")))
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "site" / "index.html"
            self.assertEqual(build_page(self.db, file), 1)
            html = file.read_text(encoding="utf-8")
        self.assertEqual(html.count("</script>"), 1)
        data = json.loads(html.split("const D=")[1].split(";\n")[0])
        self.assertEqual((data["date"], data["trend"]), ("2026-12-31", [["2026-12-31", 1]]))
        self.assertEqual([(j["title"], j["cities"], j["skills"]) for j in data["jobs"]], [(title, ["Pune"], ["Python"])])

    def test_page_is_not_built_without_jobs(self):
        with self.assertRaises(ValueError):
            build_page(self.db, Path("unused.html"))

    def test_same_day_twice(self):
        for _ in range(2):
            self.save("2026-01-01", fetched(job("1")))
        for table in ("jobs", "job_cities", "job_skills", "daily_open_jobs", "fetch_log"):
            self.assertEqual(self.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone(), (1,), table)

    def test_older_day_is_refused(self):
        self.save("2026-01-02", fetched(job("1")))
        with self.assertRaises(ValueError):
            self.save("2026-01-01", fetched(job("1")))

    def test_error_saves_nothing(self):
        with self.assertRaises(KeyError):
            self.save("2026-01-01", fetched(job("1"), {"id": "broken"}))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM jobs").fetchone(), (0,))


if __name__ == "__main__":
    unittest.main()

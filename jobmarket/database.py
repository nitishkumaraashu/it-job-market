"""Store clean jobs in SQLite and keep their history."""
import sqlite3
from pathlib import Path

from .clean import SKILL_TYPES, clean_company

SQL_DIR = Path(__file__).parent.parent / "sql"


def connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    db.executescript((SQL_DIR / "views.sql").read_text(encoding="utf-8"))
    return db


def save_day(db, day, companies, raw):
    """Save one day's fetch. Safe to run twice for the same day."""
    latest = db.execute("SELECT MAX(day) FROM fetch_log").fetchone()[0]
    if latest and day < latest:
        raise ValueError(f"{day} is older than the last saved day {latest}")
    with db:  # one transaction: everything is saved or nothing
        db.executemany("INSERT INTO skills (name, type) VALUES (?, ?) "
                       "ON CONFLICT (name) DO UPDATE SET type = excluded.type", SKILL_TYPES.items())
        skill_ids = dict(db.execute("SELECT name, skill_id FROM skills"))
        for company in companies:
            result = raw.get(f"{company['source']}:{company['slug']}")
            if result:
                save_company(db, day, company, result, skill_ids)


def save_company(db, day, company, result, skill_ids):
    cid = db.execute(
        "INSERT INTO companies (source, slug, name) VALUES (:source, :slug, :name) "
        "ON CONFLICT (source, slug) DO UPDATE SET name = excluded.name RETURNING company_id",
        {k: company[k] for k in ("source", "slug", "name")}).fetchone()[0]
    db.execute("INSERT OR REPLACE INTO fetch_log VALUES (?, ?, ?, ?, ?, ?)",
               (day, cid, result["status"], result["total"], len(result["jobs"]), result["error"]))
    if result["status"] != "ok":
        return  # no reliable answer today, so do not mark this company's jobs as closed

    rows = clean_company(company, result["jobs"])
    for row in rows:
        db.execute("""
            INSERT INTO jobs (job_id, role_id, company_id, title, department, category, is_it, level,
                              min_exp, max_exp, work_mode, url, posted_on, first_seen, last_seen)
            VALUES (:job_id, :role_id, :cid, :title, :department, :category, :is_it, :level,
                    :min_exp, :max_exp, :work_mode, :url, :posted_on, :day, :day)
            ON CONFLICT (job_id) DO UPDATE SET
                role_id = excluded.role_id, title = excluded.title, department = excluded.department,
                category = excluded.category, is_it = excluded.is_it, level = excluded.level,
                min_exp = excluded.min_exp, max_exp = excluded.max_exp, work_mode = excluded.work_mode,
                url = excluded.url, posted_on = excluded.posted_on,
                last_seen = excluded.last_seen, closed_on = NULL""",
                   {**{k: v for k, v in row.items() if k not in ("cities", "skills")}, "cid": cid, "day": day})
        db.execute("DELETE FROM job_cities WHERE job_id = ?", (row["job_id"],))
        db.execute("DELETE FROM job_skills WHERE job_id = ?", (row["job_id"],))
        db.executemany("INSERT INTO job_cities VALUES (?, ?)", [(row["job_id"], c) for c in row["cities"]])
        db.executemany("INSERT INTO job_skills VALUES (?, ?)", [(row["job_id"], skill_ids[s]) for s in row["skills"]])
    db.execute("DELETE FROM daily_open_jobs WHERE day = ? AND job_id IN "
               "(SELECT job_id FROM jobs WHERE company_id = ?)", (day, cid))
    db.executemany("INSERT INTO daily_open_jobs VALUES (?, ?)", [(day, r["job_id"]) for r in rows])
    db.execute("UPDATE jobs SET closed_on = ? WHERE company_id = ? AND closed_on IS NULL AND job_id NOT IN "
               "(SELECT job_id FROM daily_open_jobs WHERE day = ?)", (day, cid, day))

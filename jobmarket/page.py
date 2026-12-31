"""Build the dashboard web page: dashboard/template.html with the current data inside."""
import json
from collections import defaultdict
from pathlib import Path

TEMPLATE = Path(__file__).parent.parent / "dashboard" / "template.html"


def page_data(db):
    cities, skills = defaultdict(list), defaultdict(list)
    for role, city in db.execute("SELECT role_id, city FROM v_tableau_job_cities ORDER BY 1, 2"):
        cities[role].append(city)
    for role, skill in db.execute("SELECT role_id, skill FROM v_tableau_job_skills ORDER BY 1, 2"):
        skills[role].append(skill)
    jobs = db.execute("SELECT role_id, title, company, category, level, posted_on, days_open, url, data_date "
                      "FROM v_tableau_jobs ORDER BY role_id, company").fetchall()
    if not jobs:
        raise ValueError("No open IT jobs: the page is not built")
    return {
        "date": jobs[0][8],
        "trend": [list(r) for r in db.execute("SELECT day, open_roles FROM v_tableau_daily_trend ORDER BY day, category")],
        "jobs": [{"title": title, "company": company, "category": category, "level": level, "posted": posted or "",
                  "days": days, "url": url, "cities": cities[role], "skills": skills[role]}
                 for role, title, company, category, level, posted, days, url, _ in jobs],
    }


def build_page(db, file):
    """Write the page and return the number of roles in it."""
    data = page_data(db)
    # "<" is escaped so that a job title can never end the <script> block
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/", text), encoding="utf-8", newline="\n")
    return len(data["jobs"])

"""Write the v_tableau_* views to CSV files for Tableau."""
import csv

FILES = ("jobs", "job_cities", "job_skills", "daily_trend")


def export_csv(db, folder):
    """Return {file name: number of rows}."""
    folder.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name in FILES:
        cur = db.execute(f"SELECT * FROM v_tableau_{name} ORDER BY 1, 2")
        rows = cur.fetchall()
        # utf-8-sig: Excel then shows special characters correctly too
        with open(folder / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(c[0] for c in cur.description)
            writer.writerows(rows)
        counts[f"{name}.csv"] = len(rows)
    return counts

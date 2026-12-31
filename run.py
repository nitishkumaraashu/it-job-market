"""Fetch -> clean -> save.

python run.py              fetch today's jobs and save them
python run.py --from-raw   clean today's already downloaded data again (after changing the rules)
python run.py --report     only print the results of sql/analysis.sql
python run.py --export     only write the CSV files for Tableau to data/tableau
python run.py --page       only build the web page site/index.html
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from jobmarket.clean import IST
from jobmarket.database import SQL_DIR, connect, save_day
from jobmarket.export import export_csv
from jobmarket.fetch import fetch_all, load_raw
from jobmarket.page import build_page

ROOT = Path(__file__).parent


def report(db):
    for block in (SQL_DIR / "analysis.sql").read_text(encoding="utf-8").split(";\n"):
        if not block.strip():
            continue
        print("\n" + block.strip().splitlines()[0])
        cur = db.execute(block)
        rows = [[c[0] for c in cur.description]] + [["" if v is None else str(v) for v in r] for r in cur]
        widths = [max(map(len, col)) for col in zip(*rows)]
        for r in rows:
            print("  " + "  ".join(v.ljust(w) for v, w in zip(r, widths)).rstrip())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-raw", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--export", action="store_true")
    ap.add_argument("--page", action="store_true")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "tableau", help="folder for --export")
    ap.add_argument("--db", type=Path, default=ROOT / "data" / "jobs.db", help="database file")
    args = ap.parse_args()

    (ROOT / "data").mkdir(exist_ok=True)
    db = connect(args.db)
    if args.report:
        return report(db)
    if args.export:
        for name, rows in export_csv(db, args.out).items():
            print(f"{name}: {rows} rows")
        return
    if args.page:
        file = ROOT / "site" / "index.html"
        print(f"Web page: {build_page(db, file)} roles")
        return

    companies = json.loads((ROOT / "config" / "companies.json").read_text(encoding="utf-8"))
    day = datetime.now(IST).date().isoformat()
    raw_file = ROOT / "data" / "raw" / f"{day}.json.gz"
    raw = load_raw(raw_file) if args.from_raw else fetch_all(companies, raw_file)
    save_day(db, day, companies, raw)

    bad = {k: r for k, r in raw.items() if r["status"] != "ok"}
    print(f"{day}: {len(raw) - len(bad)} of {len(raw)} companies ok")
    for key, r in bad.items():
        print(f"  {key}: {r['status']} {r['error'] or ''}")
    print("Open postings: {}, IT postings: {}, distinct IT roles: {}".format(*db.execute(
        "SELECT COUNT(*), SUM(is_it), COUNT(DISTINCT CASE WHEN is_it THEN role_id END) "
        "FROM jobs WHERE closed_on IS NULL").fetchone()))
    if len(bad) > len(raw) / 2:
        sys.exit("More than half of the companies failed: check the internet connection.")


if __name__ == "__main__":
    main()

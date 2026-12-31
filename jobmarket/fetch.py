"""Download open jobs from the public Greenhouse and Lever job-board APIs."""
import gzip
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from .clean import find_cities, places_of

URLS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
}
HEADERS = {"User-Agent": "job-market-dashboard/1.0", "Accept-Encoding": "gzip"}


def get_json(url, tries=3):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=45) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise  # e.g. 404: the board has moved, so retrying is pointless
            error = e
        except (OSError, EOFError, ValueError) as e:
            error = e
        if attempt < tries - 1:
            time.sleep(2 * (attempt + 1))
    raise error


def fetch_company(company):
    """Return {status, error, total, jobs}; one failing company never stops the others."""
    try:
        data = get_json(URLS[company["source"]].format(company["slug"]))
        jobs = data["jobs"] if company["source"] == "greenhouse" else data
        india = [j for j in jobs if find_cities(places_of(company["source"], j))]
        status = "ok" if jobs else "empty"
        return {"status": status, "error": None, "total": len(jobs), "jobs": india}
    except Exception as e:
        return {"status": "failed", "error": f"{type(e).__name__}: {e}"[:200], "total": 0, "jobs": []}


def fetch_slowly(companies):
    """One request at a time: api.lever.co/robots.txt asks for a crawl delay of 1 second."""
    results = []
    for company in companies:
        results.append(fetch_company(company))
        time.sleep(1)
    return results


def fetch_all(companies, raw_file):
    lever = [c for c in companies if c["source"] == "lever"]
    others = [c for c in companies if c["source"] != "lever"]
    with ThreadPoolExecutor(max_workers=7) as pool:
        lever_results = pool.submit(fetch_slowly, lever)
        results = list(pool.map(fetch_company, others)) + lever_results.result()
    data = {f"{c['source']}:{c['slug']}": r for c, r in zip(others + lever, results)}
    raw_file.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(raw_file, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    return data


def load_raw(raw_file):
    with gzip.open(raw_file, "rt", encoding="utf-8") as f:
        return json.load(f)

"""Turn raw postings into clean rows: cities, category, experience and skills."""
import hashlib
import html
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))

# ---------- cities ----------
CITIES = {
    "Bengaluru": r"bengaluru|bangalore|\bblr\b",
    "Hyderabad": r"hyderabad",
    "Pune": r"\bpune\b",
    "Mumbai": r"mumbai|\bthane\b",
    "Chennai": r"chennai",
    "Gurugram": r"gurgaon|gurugram",
    "Noida": r"\bnoida\b",
    "Delhi": r"\bdelhi\b",
    "Kolkata": r"kolkata",
    "Ahmedabad": r"ahmedabad",
    "Jaipur": r"\bjaipur\b",
    "Kochi": r"\bkochi\b|\bcochin\b",
    "Indore": r"\bindore\b",
    "Chandigarh": r"chandigarh|\bmohali\b",
    "Bhubaneswar": r"bhubaneswar",
    "Coimbatore": r"coimbatore",
    "Lucknow": r"\blucknow\b",
}
CITIES = {k: re.compile(v, re.I) for k, v in CITIES.items()}
INDIA = re.compile(r"\bindia\b", re.I)  # \b so that "Indiana" does not match


def find_cities(places):
    text = " | ".join(places)
    found = [c for c, rx in CITIES.items() if rx.search(text)]
    return found or (["India (city not stated)"] if INDIA.search(text) else [])


# ---------- text ----------
def to_lines(raw_html):
    """HTML (possibly escaped twice) -> list of clean text lines."""
    text = html.unescape(raw_html or "")
    text = re.sub(r"(?i)<\s*(br|/p|/div|/li|/h\d|/ul|/tr)[^>]*>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    lines = (re.sub(r"\s+", " ", x).strip() for x in text.split("\n"))
    return [x for x in lines if x]


def boilerplate(postings, share=0.6, min_titles=5):
    """Lines repeated in most of a company's jobs ("About us"), not requirements."""
    by_title = {}
    for p in postings:
        by_title.setdefault(p["title"].lower(), set()).update(p["lines"])
    if len(by_title) < min_titles:
        return set()
    counts = Counter(line for lines in by_title.values() for line in lines)
    return {line for line, n in counts.items() if n >= share * len(by_title)}


# ---------- category (first match wins, so order matters) ----------
NON_IT = re.compile(
    r"\b(sales|account (executive|manager|director)|business development|recruit\w*|talent|"
    r"marketing|legal|counsel|finance|financial|accountant|accounting|audit\w*|tax|payroll|"
    r"collections?|procurement|product management|program management|learning & development|gtm lead|cluster head|"
    r"purchase|human resources|hr|hrbp|people partner|"
    r"customer success|copywriter|content|partner manager|executive assistant|"
    r"program manager|project manager|product manager|chief of staff|treasury|compliance)\b", re.I)
STRONG_IT = re.compile(r"\b(software|developer|sde|sdet|devops|sre|full[- ]?stack|back[- ]?end|front[- ]?end (developer|engineer)|"
                       r"data (engineer|scientist|analyst)|(ai|ml|machine learning|principal|staff) engineer)\b|\bengineering manager\b", re.I)
CATEGORIES = [
    ("QA & Testing", r"\b(sdet|qa|quality (assurance|engineer\w*)|test(ing)?( automation)? engineer|automation test\w*|test automation|automation & quality|ui test|testing & automation|in test|tester)\b"),
    ("Security", r"\b(security|secops|siem|devsecops|soc analyst|threat|vulnerability|penetration|appsec|infosec|iam|malware)\b"),
    ("AI & Data Science", r"\b(machine learning|ml|mlops|ai|data scien\w*|applied scien\w*|research scientist|nlp|llm|deep learning)\b.*|\bai/ml\b"),
    ("Data Engineering", r"\b(dataops|data (engineer\w*|platform|architect\w*|warehouse)|etl|big data|analytics engineer\w*)\b"),
    ("Data Analytics & BI", r"\b(data analy\w*|business analy\w*|analytics|bi (developer|engineer|analyst)|business intelligence|product analyst|decision scien\w*)\b"),
    ("DevOps, Cloud & SRE", r"\b(devops|sre|site reliability|reliability engineer|cloud|infrastructure|platform engineer\w*|kubernetes|production engineer\w*|systems? (engineer|administrator)|release engineer|observability)\b"),
    ("Database", r"\b(database|dba)\b"),
    ("Mobile", r"\b(android|ios|mobile|flutter|react native)\b"),
    ("Full Stack", r"\bfull[- ]?stack\b"),
    ("Frontend", r"\b(front[- ]?end|ui (developer|engineer)|react|angular)\b"),
    ("Backend", r"\b(back[- ]?end|java|python|golang|node(\.?js)?|api) ?(developer|engineer)?\b"),
    ("IT Support & ITSM", r"\b(it (support|operations|service|analyst|engineer|admin\w*|specialist|manager)|service ?desk|help ?desk|itsm|servicenow|desktop support|"
                          r"technical support|platform support|support engineer\w*|tse|technical services engineer|incident (manage\w*|response)|network\w* (engineer|admin\w*))\b"),
    ("Enterprise Apps & Integration", r"\b(salesforce|sap|workday|netsuite|oracle|power apps|integration (developer|engineer|consultant)|business systems|implementation (engineer|consultant)|solutions? (engineer|architect\w*|consultant)|enterprise architect|technical (consultant|account)|professional services)\b"),
    ("Software Engineering", r"\b(software|developer|sde|sde[- ]?\w+|programmer|engineering (manager|lead)|(manager|director),? (of )?engineering|application development|fde|forward deployed \w+|member of technical staff|mts|"
                             r"(staff|senior|principal|lead|associate|founding|forward deployed|performance) engineer|engineer|technical lead|tech lead|(software|technical|solution) architect)\b"),
]
CATEGORIES = [(n, re.compile(p, re.I)) for n, p in CATEGORIES]


def categorise(title):
    """Return (category, is_it) from the job title."""
    if NON_IT.search(title) and not STRONG_IT.search(title):
        return "Non-IT", 0
    for name, rx in CATEGORIES:
        if rx.search(title):
            return name, 1
    return "Non-IT", 0


# ---------- experience ----------
YEARS = re.compile(
    r"(?<![\d.])(\d{1,2})(?:\.\d)?\s*(?:\+|plus)?\s*(?:(?:-|–|—|to)\s*(\d{1,2})(?:\.\d)?\s*\+?)?\s*(?:years?|yrs?)\b", re.I)


NOT_A_REQUIREMENT = re.compile(
    r"\b(founders?|founded|combined|collective|recession|years? ago|preferred|nice to have|bonus|ideally|"
    r"for (over|more than|nearly|the (past|last))|(past|last|next) \d+)\b", re.I)


def find_experience(title, lines):
    """Required years as (min, max). A range in the title wins; otherwise the highest
    minimum counts, because "6+ years overall, 2+ years in Python" needs 6 years."""
    found = []
    for line in [title] + lines:
        if NOT_A_REQUIREMENT.search(line):
            continue
        for m in YEARS.finditer(line):
            near = line[max(0, m.start() - 80): m.end() + 120].lower()
            # "5+ years in security" at the start of a bullet is a requirement too
            if line is not title and "experience" not in near and m.start() > 40:
                continue
            low = int(m.group(1))
            high = int(m.group(2)) if m.group(2) else None
            if low <= 20 and (high is None or low <= high <= 30):
                found.append((low, high))
        if line is title and found:
            break
    return max(found, key=lambda x: x[0]) if found else (None, None)


def find_level(title, min_exp):
    """Seniority: the stated years decide, otherwise the title."""
    t = title.lower()
    if re.search(r"\b(intern|internship|apprentice|trainee|fresher|graduate|new grad)\b", t):
        return "Fresher / Intern"
    if min_exp is not None:
        return ("Fresher / Intern" if min_exp < 1 else "Junior (1-2 yrs)" if min_exp < 3
                else "Mid (3-5 yrs)" if min_exp < 6 else "Senior (6+ yrs)")
    if re.search(r"\b(staff|principal|director|head|vp|architect|manager|senior|sr|lead)\b", t):
        return "Senior (from title)"
    return "Not stated"


# ---------- skills ----------
_LANG = r"(?:Java|Python|Rust|C\+\+|Scala|Kotlin|Ruby|Node|Golang|TypeScript|JavaScript)"
SKILLS = {  # name: (type, pattern, case sensitive?)
    "Python": ("Language", r"\bpython\b", 0),
    "Java": ("Language", r"\bjava\b(?!\s*script)", 0),
    "JavaScript": ("Language", r"\bjava\s?script\b", 0),
    "TypeScript": ("Language", r"\btypescript\b", 0),
    "Go": ("Language", rf"\b[Gg]olang\b|\bGo\b(?=\s*[,/;)])|(?<=[,/(])\s?Go\b(?![- ]to)|\bGo\b(?=\s+(?:or|and)\s+{_LANG})|(?<=\bor )Go\b(?![- ]to)", 1),
    "C++": ("Language", r"(?<!\w)c\+\+", 0),
    "C#": ("Language", r"(?<!\w)c#", 0),
    "Rust": ("Language", r"\bRust\b", 1),
    "Scala": ("Language", r"\bscala\b", 0),
    "Kotlin": ("Language", r"\bkotlin\b", 0),
    "Swift": ("Language", r"\bSwift(?:UI)?\b", 1),
    "Ruby": ("Language", r"\bruby\b", 0),
    "PHP": ("Language", r"\bphp\b", 0),
    "R": ("Language", r"(?<=[,(/])\s?R(?=\s*[,)/.;])|\bPython (?:or|and) R\b|\bR (?:or|and) Python\b", 1),
    "Shell / Bash": ("Language", r"\bbash\b|\bshell script\w*", 0),
    "PowerShell": ("Language", r"\bpowershell\b", 0),
    "SQL": ("Data", r"\bsql\b", 0),
    "Excel": ("Data", r"\b(?:MS|Microsoft|Advanced) Excel\b|\bExcel\b(?=\s*[,/;).&]| and | or | skills)(?!\s+(?:and|or)\s+(?:grow|thrive))", 1),
    "Power BI": ("Data", r"\bpower\s?bi\b", 0),
    "Tableau": ("Data", r"\btableau\b", 0),
    "Looker": ("Data", r"\blooker\b", 0),
    "Pandas": ("Data", r"\bpandas\b", 0),
    "Spark": ("Data", r"\bpyspark\b|\b(?<!to )(?<!that )spark\b", 0),
    "Kafka": ("Data", r"\bkafka\b", 0),
    "Airflow": ("Data", r"\bairflow\b", 0),
    "dbt": ("Data", r"\bdbt\b", 0),
    "Snowflake": ("Data", r"\bsnowflake\b", 0),
    "Databricks": ("Data", r"\bdatabricks\b", 0),
    "BigQuery": ("Data", r"\bbig\s?query\b", 0),
    "Hadoop": ("Data", r"\bhadoop\b", 0),
    "PostgreSQL": ("Database", r"\bpostgres(?:ql)?\b", 0),
    "MySQL": ("Database", r"\bmysql\b", 0),
    "MongoDB": ("Database", r"\bmongo\s?db\b", 0),
    "Redis": ("Database", r"\bredis\b", 0),
    "Cassandra": ("Database", r"\bcassandra\b", 0),
    "Elasticsearch": ("Database", r"\belastic\s?search\b", 0),
    "React": ("Web", r"\bReact(?:\.?[Jj][Ss])?\b(?! Native)", 1),
    "Angular": ("Web", r"\bangular\b", 0),
    "Vue": ("Web", r"\bvue(?:\.?js)?\b", 0),
    "Node.js": ("Web", r"\bnode\.?\s?js\b", 0),
    "HTML/CSS": ("Web", r"\bhtml5?\b|\bcss3?\b", 0),
    "Spring": ("Web", r"\bSpring\s?(?:Boot|MVC|Framework|Cloud)\b|\bSpring\b(?=\s*[,/)])", 1),
    "Django / Flask": ("Web", r"\bdjango\b|\bflask\b|\bfastapi\b", 0),
    ".NET": ("Web", r"(?<!\w)\.net\b|\bdotnet\b", 0),
    "GraphQL": ("Web", r"\bgraphql\b", 0),
    "REST APIs": ("Web", r"\bREST(?:ful)?\b", 1),
    "React Native": ("Mobile", r"\breact native\b", 0),
    "Flutter": ("Mobile", r"\bflutter\b", 0),
    "Android": ("Mobile", r"\bandroid\b", 0),
    "iOS": ("Mobile", r"\bios\b", 0),
    "AWS": ("Cloud & DevOps", r"\baws\b|\bamazon web services\b", 0),
    "Azure": ("Cloud & DevOps", r"\bazure\b", 0),
    "GCP": ("Cloud & DevOps", r"\bgcp\b|\bgoogle cloud\b", 0),
    "Docker": ("Cloud & DevOps", r"\bdocker\b", 0),
    "Kubernetes": ("Cloud & DevOps", r"\bkubernetes\b|\bk8s\b", 0),
    "Terraform": ("Cloud & DevOps", r"\bterraform\b", 0),
    "Ansible": ("Cloud & DevOps", r"\bansible\b", 0),
    "Jenkins": ("Cloud & DevOps", r"\bjenkins\b", 0),
    "CI/CD": ("Cloud & DevOps", r"\bci\s?/\s?cd\b", 0),
    "Git": ("Cloud & DevOps", r"\bgit\b", 0),
    "GitLab": ("Cloud & DevOps", r"\bgitlab\b", 0),
    "Linux": ("Cloud & DevOps", r"\blinux\b", 0),
    "Datadog": ("Cloud & DevOps", r"\bdatadog\b", 0),
    "Grafana / Prometheus": ("Cloud & DevOps", r"\bgrafana\b|\bprometheus\b", 0),
    "Splunk": ("Cloud & DevOps", r"\bsplunk\b", 0),
    "Selenium": ("Testing", r"\bselenium\b", 0),
    "Playwright / Cypress": ("Testing", r"\bplaywright\b|\bcypress\b", 0),
    "Machine Learning": ("AI", r"\bmachine learning\b|\bml\b", 0),
    "LLM / GenAI": ("AI", r"\bllms?\b|\bgen(?:erative)?[- ]?ai\b|\blarge language models?\b", 0),
    "PyTorch / TensorFlow": ("AI", r"\bpytorch\b|\btensorflow\b", 0),
    "ServiceNow": ("ITSM & Business", r"\bservice\s?now\b", 0),
    "ITIL": ("ITSM & Business", r"\bitil\b", 0),
    "Jira": ("ITSM & Business", r"\bjira\b", 0),
    "Salesforce": ("ITSM & Business", r"\bsalesforce\b", 0),
    "SAP": ("ITSM & Business", r"\bSAP\b", 1),
    "Okta": ("ITSM & Business", r"\bokta\b", 0),
    "Networking (TCP/IP)": ("ITSM & Business", r"\btcp\s?/\s?ip\b|\bdns\b", 0),
}
SKILL_TYPES = {k: v[0] for k, v in SKILLS.items()}
# Patterns that ignore case run on lower-cased text: much faster than re.I.
_SKILL_RX = {k: (re.compile(p), case) for k, (_, p, case) in SKILLS.items()}


def find_skills(text, ignore=()):
    """Skills in the text. `ignore` = the company's own products (Okta at Okta is no demand signal)."""
    lower = text.lower()
    return [k for k, (rx, case) in _SKILL_RX.items() if k not in ignore and rx.search(text if case else lower)]


# ---------- putting it together ----------
def places_of(source, job):
    """All location strings of a posting."""
    if source == "greenhouse":
        return [(job.get("location") or {}).get("name") or ""]
    c = job.get("categories") or {}
    places = [c.get("location") or ""] + list(c.get("allLocations") or [])
    return places + (["India"] if job.get("country") == "IN" else [])


def parse(source, job):
    """Bring both APIs to one common shape."""
    if source == "greenhouse":
        dept = (job.get("departments") or [{}])[0].get("name")
        posted = datetime.fromisoformat(job["first_published"]) if job.get("first_published") else None
        return {"title": job["title"], "places": places_of(source, job), "department": dept, "url": job["absolute_url"],
                "mode": places_of(source, job)[0], "posted": posted, "lines": to_lines(job.get("content"))}
    c = job.get("categories") or {}
    body = "\n".join([job.get("description") or ""]
                     + [f"<p>{x.get('text', '')}</p>{x.get('content', '')}" for x in job.get("lists") or []]
                     + [job.get("additional") or ""])
    posted = datetime.fromtimestamp(job["createdAt"] / 1000, timezone.utc) if job.get("createdAt") else None
    return {"title": job["text"], "places": places_of(source, job), "department": c.get("department") or c.get("team"),
            "url": job["hostedUrl"], "mode": job.get("workplaceType") or "", "posted": posted, "lines": to_lines(body)}


def work_mode(text):
    t = text.lower()
    return ("Remote" if "remote" in t else "Hybrid" if "hybrid" in t
            else "On-site" if re.search(r"on-?site|in-?office", t) else "Not stated")


def clean_company(company, raw_jobs):
    """All raw jobs of one company -> clean rows."""
    postings = []
    for job in raw_jobs:
        p = parse(company["source"], job)
        p["title"] = re.sub(r"\s+", " ", p["title"]).strip()
        p["id"] = f"{company['source']}:{company['slug']}:{job['id']}"
        postings.append(p)
    skip = boilerplate(postings)
    rows = []
    for p in postings:
        lines = [x for x in p["lines"] if x not in skip]
        low, high = find_experience(p["title"], lines)
        category, is_it = categorise(p["title"])
        # Same title and text posted once per city = one role.
        key = "|".join([company["slug"], p["title"].lower(), " ".join(p["lines"])])
        rows.append({
            "job_id": p["id"],
            "role_id": hashlib.sha1(key.encode()).hexdigest()[:16],
            "title": p["title"],
            "department": p["department"],
            "category": category,
            "is_it": is_it,
            "level": find_level(p["title"], low),
            "min_exp": low,
            "max_exp": high,
            "work_mode": work_mode(p["mode"]),
            "url": p["url"],
            "posted_on": p["posted"].astimezone(IST).date().isoformat() if p["posted"] else None,
            "cities": find_cities(p["places"]),
            # only IT jobs are analysed, so skip the slow search for the rest
            "skills": find_skills("\n".join([p["title"]] + lines), company.get("own_products", ())) if is_it else [],
        })
    return rows

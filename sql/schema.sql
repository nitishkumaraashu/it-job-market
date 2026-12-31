CREATE TABLE IF NOT EXISTS companies (
    company_id INTEGER PRIMARY KEY,
    source     TEXT NOT NULL,
    slug       TEXT NOT NULL,
    name       TEXT NOT NULL,
    UNIQUE (source, slug)
);

-- One row per posting. A role advertised once per city has several postings
-- with the same role_id, so count DISTINCT role_id for "how many jobs".
CREATE TABLE IF NOT EXISTS jobs (
    job_id     TEXT PRIMARY KEY,
    role_id    TEXT NOT NULL,
    company_id INTEGER NOT NULL REFERENCES companies,
    title      TEXT NOT NULL,
    department TEXT,
    category   TEXT NOT NULL,
    is_it      INTEGER NOT NULL CHECK (is_it IN (0, 1)),
    level      TEXT NOT NULL,
    min_exp    INTEGER,
    max_exp    INTEGER,
    work_mode  TEXT NOT NULL,
    url        TEXT NOT NULL,
    posted_on  TEXT,
    first_seen TEXT NOT NULL,
    last_seen  TEXT NOT NULL,
    closed_on  TEXT              -- NULL while the job is open
);
CREATE INDEX IF NOT EXISTS jobs_role ON jobs (role_id);

CREATE TABLE IF NOT EXISTS job_cities (
    job_id TEXT NOT NULL REFERENCES jobs,
    city   TEXT NOT NULL,
    PRIMARY KEY (job_id, city)
);

CREATE TABLE IF NOT EXISTS skills (
    skill_id INTEGER PRIMARY KEY,
    name     TEXT NOT NULL UNIQUE,
    type     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS job_skills (
    job_id   TEXT NOT NULL REFERENCES jobs,
    skill_id INTEGER NOT NULL REFERENCES skills,
    PRIMARY KEY (job_id, skill_id)
);

-- Which jobs were open on which day: the basis for trends.
CREATE TABLE IF NOT EXISTS daily_open_jobs (
    day    TEXT NOT NULL,
    job_id TEXT NOT NULL REFERENCES jobs,
    PRIMARY KEY (day, job_id)
);

CREATE TABLE IF NOT EXISTS fetch_log (
    day        TEXT NOT NULL,
    company_id INTEGER NOT NULL REFERENCES companies,
    status     TEXT NOT NULL,    -- ok / empty / failed
    jobs_total INTEGER NOT NULL,
    jobs_india INTEGER NOT NULL,
    error      TEXT,
    PRIMARY KEY (day, company_id)
);

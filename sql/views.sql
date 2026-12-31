DROP VIEW IF EXISTS v_open_it_jobs;
CREATE VIEW v_open_it_jobs AS
SELECT j.*, c.name AS company
FROM jobs j JOIN companies c USING (company_id)
WHERE j.closed_on IS NULL AND j.is_it = 1;

DROP VIEW IF EXISTS v_skill_demand;
CREATE VIEW v_skill_demand AS
SELECT s.name AS skill, s.type,
       COUNT(DISTINCT j.role_id)    AS roles,
       COUNT(DISTINCT j.company_id) AS companies,
       ROUND(100.0 * COUNT(DISTINCT j.role_id)
             / (SELECT COUNT(DISTINCT role_id) FROM v_open_it_jobs), 1) AS pct_of_it_roles
FROM v_open_it_jobs j
JOIN job_skills USING (job_id)
JOIN skills s USING (skill_id)
GROUP BY s.skill_id;

DROP VIEW IF EXISTS v_city_demand;
CREATE VIEW v_city_demand AS
SELECT city, COUNT(DISTINCT role_id) AS roles, COUNT(DISTINCT company_id) AS companies
FROM v_open_it_jobs JOIN job_cities USING (job_id)
GROUP BY city;

DROP VIEW IF EXISTS v_daily_trend;
CREATE VIEW v_daily_trend AS
SELECT d.day, j.category, COUNT(DISTINCT j.role_id) AS roles
FROM daily_open_jobs d JOIN jobs j USING (job_id)
WHERE j.is_it = 1
GROUP BY d.day, j.category;

-- ---------- tables for Tableau (written to CSV by jobmarket/export.py) ----------
-- One row per open IT role, however many cities it is advertised in.
DROP VIEW IF EXISTS v_tableau_jobs;
CREATE VIEW v_tableau_jobs AS
SELECT role_id, company, title, category, level,
       CASE level WHEN 'Fresher / Intern' THEN 1 WHEN 'Junior (1-2 yrs)' THEN 2
                  WHEN 'Mid (3-5 yrs)' THEN 3 WHEN 'Senior (6+ yrs)' THEN 4
                  WHEN 'Senior (from title)' THEN 5 ELSE 6 END AS level_order,
       min_exp, max_exp, work_mode,
       MIN(posted_on) AS posted_on, MIN(first_seen) AS first_seen,
       (SELECT MAX(day) FROM fetch_log) AS data_date,
       CAST(julianday((SELECT MAX(day) FROM fetch_log)) - julianday(MIN(posted_on)) AS INTEGER) AS days_open,
       MIN(url) AS url
FROM v_open_it_jobs
GROUP BY role_id;

DROP VIEW IF EXISTS v_tableau_job_cities;
CREATE VIEW v_tableau_job_cities AS
SELECT DISTINCT role_id, city FROM v_open_it_jobs JOIN job_cities USING (job_id);

DROP VIEW IF EXISTS v_tableau_job_skills;
CREATE VIEW v_tableau_job_skills AS
SELECT DISTINCT j.role_id, s.name AS skill, s.type AS skill_type
FROM v_open_it_jobs j JOIN job_skills USING (job_id) JOIN skills s USING (skill_id);

DROP VIEW IF EXISTS v_tableau_daily_trend;
CREATE VIEW v_tableau_daily_trend AS
SELECT day, category, roles AS open_roles FROM v_daily_trend;

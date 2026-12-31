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

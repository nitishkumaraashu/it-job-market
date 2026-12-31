-- 1. Most wanted skills
SELECT skill, type, roles, companies, pct_of_it_roles
FROM v_skill_demand ORDER BY roles DESC LIMIT 15;

-- 2. Jobs by city
SELECT * FROM v_city_demand ORDER BY roles DESC;

-- 3. Jobs by category
SELECT category, COUNT(DISTINCT role_id) AS roles, COUNT(DISTINCT company_id) AS companies
FROM v_open_it_jobs GROUP BY category ORDER BY roles DESC;

-- 4. Jobs by experience level
SELECT level, COUNT(DISTINCT role_id) AS roles
FROM v_open_it_jobs GROUP BY level ORDER BY roles DESC;

-- 5. Which skill to learn next if you already know SQL?
--    (skills that most often appear in the same job as SQL)
WITH sql_jobs AS (
    SELECT j.job_id, j.role_id
    FROM v_open_it_jobs j JOIN job_skills USING (job_id) JOIN skills s USING (skill_id)
    WHERE s.name = 'SQL'
)
SELECT s.name AS skill, COUNT(DISTINCT q.role_id) AS roles_with_sql,
       ROUND(100.0 * COUNT(DISTINCT q.role_id) / (SELECT COUNT(DISTINCT role_id) FROM sql_jobs), 1) AS pct
FROM sql_jobs q JOIN job_skills USING (job_id) JOIN skills s USING (skill_id)
WHERE s.name <> 'SQL'
GROUP BY s.skill_id ORDER BY roles_with_sql DESC LIMIT 10;

-- 6. Top 3 skills in each category
SELECT category, skill, roles FROM (
    SELECT j.category, s.name AS skill, COUNT(DISTINCT j.role_id) AS roles,
           ROW_NUMBER() OVER (PARTITION BY j.category ORDER BY COUNT(DISTINCT j.role_id) DESC, s.name) AS rn
    FROM v_open_it_jobs j JOIN job_skills USING (job_id) JOIN skills s USING (skill_id)
    GROUP BY j.category, s.skill_id
) WHERE rn <= 3 ORDER BY category, rn;

-- 7. Companies hiring the most
SELECT company, COUNT(DISTINCT role_id) AS roles
FROM v_open_it_jobs GROUP BY company ORDER BY roles DESC LIMIT 10;

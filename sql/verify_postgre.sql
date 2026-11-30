-- Verify PostgreSQL : docker compose exec postgres psql -U f1_user -d f1_analytics


SELECT COUNT(*) FROM drivers WHERE session_key = 9839;

SELECT COUNT(*) FROM laps WHERE session_key = 9839;

SELECT
    d.full_name,
    COUNT(l.lap_number) AS laps,
    ROUND(MIN(l.lap_duration)::numeric, 3) AS best_lap
FROM drivers d
JOIN laps l
    ON d.session_key = l.session_key
    AND d.driver_number = l.driver_number
WHERE d.session_key = 9839
  AND l.lap_duration IS NOT NULL
  AND l.is_pit_out_lap IS NOT TRUE
GROUP BY d.full_name
ORDER BY MIN(l.lap_duration);


-- Exit with \q.
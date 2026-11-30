-- Verify the Gold data
-- Connect to PostgreSQL again:
-- docker compose exec postgres psql -U f1_user -d f1_analytics


-- Check the row count:
SELECT COUNT(*) FROM gold_driver_performance;


-- Preview the driver rankings:

SELECT
    year,
    session_key,
    driver_number,
    best_lap_seconds,
    average_lap_seconds,
    valid_lap_count,
    best_lap_rank
FROM gold_driver_performance
ORDER BY year, session_key, best_lap_rank
LIMIT 20;



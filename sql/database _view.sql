-- database view to make pipeline history easier to inspect
DROP VIEW IF EXISTS pipeline_run_summary;

CREATE VIEW pipeline_run_summary AS
SELECT
    run_id,
    year,
    session_key,
    status,
    started_at,
    finished_at,
    ROUND(
        EXTRACT(EPOCH FROM (finished_at - started_at))::numeric,
        2
    ) AS duration_seconds,
    sessions_synced,
    drivers_processed,
    laps_processed,
    silver_driver_rows,
    silver_lap_rows,
    gold_rows,
    silver_validation_status,
    gold_validation_status,
    error_message
FROM pipeline_runs;

-- Then query it with:


SELECT *
FROM pipeline_run_summary
ORDER BY started_at DESC;
-- Inspect your observability table after creating pipeline observability layer.
SELECT
    run_id,
    year,
    session_key,
    status,
    sessions_synced,
    drivers_processed,
    laps_processed,
    silver_driver_rows,
    silver_lap_rows,
    gold_rows,
    silver_validation_status,
    gold_validation_status,
    started_at,
    finished_at,
    error_message
FROM pipeline_runs
ORDER BY started_at DESC;

-- docker testing command to run the pipeline metrics job for a specific year and session key.
-- docker exec f1-spark-worker python /opt/spark/jobs/pipeline_metrics.py 2025 9839
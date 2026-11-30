-- pipeline observability layer


CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id VARCHAR(255) PRIMARY KEY,
    dag_id VARCHAR(255) NOT NULL,

    year INTEGER,
    session_key BIGINT,

    status VARCHAR(30) NOT NULL DEFAULT 'running',

    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,

    sessions_synced INTEGER DEFAULT 0,
    drivers_processed INTEGER DEFAULT 0,
    laps_processed INTEGER DEFAULT 0,

    silver_driver_rows INTEGER DEFAULT 0,
    silver_lap_rows INTEGER DEFAULT 0,
    gold_rows INTEGER DEFAULT 0,

    silver_validation_status VARCHAR(30),
    gold_validation_status VARCHAR(30),

    error_message TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT pipeline_runs_status_check
        CHECK (status IN ('running', 'success', 'failed'))
);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_started_at
ON pipeline_runs (started_at DESC);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_session
ON pipeline_runs (year, session_key);

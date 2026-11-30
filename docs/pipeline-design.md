# Data Pipeline Design

## 1. Overview

The Formula 1 data pipeline collects historical racing data from OpenF1, processes it through multiple data layers, validates the transformed datasets, and loads analytical results into PostgreSQL.

Apache Airflow orchestrates the workflow, while Apache PySpark performs the data transformations.

The pipeline follows a medallion style architecture:

- Bronze: raw data ingestion.
- Silver: data cleaning and standardization.
- Gold: analytical transformations.

## 2. Pipeline Architecture

```text
              OpenF1 API
                   |
                   v
             Airflow DAG
                   |
                   v
             Bronze Layer
               Raw JSON
                   |
                   v
          bronze_to_silver.py
                   |
                   v
             Silver Layer
            Cleaned Parquet
                   |
                   v
          validate_silver.py
                   |
                   v
           silver_to_gold.py
                   |
                   v
              Gold Layer
          Aggregated Parquet
                   |
                   v
         gold_to_postgres.py
                   |
                   v
             PostgreSQL
                   |
                   v
           validate_gold.py
```

## 3. Airflow Workflow

The `f1_race_ingestion` DAG coordinates the complete workflow.

### Task 1: start_pipeline_run

Creates a pipeline execution record in PostgreSQL.

The record is initially marked as running.

### Task 2: sync_sessions

Retrieves Formula 1 session metadata from OpenF1 and synchronizes it through the backend.

### Task 3: select_latest_race

Selects the latest eligible 2025 race session using session type and start date information.

The selected session key is passed to downstream tasks.

### Task 4: save_bronze_snapshot

Retrieves raw driver and lap information from OpenF1.

The original JSON responses are stored as timestamped snapshots in the Bronze directory.

### Task 5: ingest_drivers_and_laps

Calls the backend ingestion endpoint to load driver and lap records into PostgreSQL.

### Task 6: validate_ingested_data

Checks that the ingestion process produced usable records.

The task verifies that the expected driver and performance data can be retrieved.

### Task 7: bronze_to_silver

Executes the `bronze_to_silver.py` Spark job.

The job:

- Reads raw JSON snapshots.
- Casts fields into appropriate data types.
- Removes invalid records.
- Handles duplicate records.
- Filters invalid lap durations.
- Writes cleaned Parquet datasets.
- Partitions data by year and session key.

### Task 8: validate_silver_data

Executes the Silver validation job.

The validation checks:

- Driver and lap record counts.
- Null values.
- Duplicate keys.
- Invalid lap durations.
- Invalid sector values.
- Driver references.

### Task 9: silver_to_gold

Executes the `silver_to_gold.py` Spark job.

The transformation aggregates driver performance metrics, including:

- Fastest lap.
- Average lap time.
- Valid lap count.
- Best sector times.
- Best lap ranking.

The output is written to the Gold Parquet layer.

### Task 10: gold_to_postgres

Executes the `gold_to_postgres.py` job.

The job reads the Gold Parquet dataset and loads the analytical results into PostgreSQL.

Batch upserts are used to support repeatable loading.

### Task 11: validate_gold_data

Executes the Gold validation job.

The job compares the Gold Parquet output against the PostgreSQL analytical table.

It checks:

- Total record counts.
- Missing PostgreSQL keys.
- Unexpected PostgreSQL records.
- Metric mismatches.

The pipeline fails validation if the datasets do not match.

### Task 12: finalize_pipeline_run

Updates the pipeline execution record with the final status, timestamps, metrics, and validation results.

The task uses an `ALL_DONE` trigger rule so that finalization can run even when an upstream task fails.

## 4. Bronze Layer

**Purpose:** Preserve source data in its original JSON representation.

Source datasets currently include:

- Drivers
- Laps

Example directory:

```text
data/bronze/
└── year=2025/
    └── session_key=9839/
        ├── drivers_*.json
        └── laps_*.json
```

Timestamped snapshots preserve the retrieved API responses and provide input for downstream processing.

## 5. Silver Layer

**Purpose:** Produce clean, standardized datasets suitable for analytical processing.

The Bronze-to-Silver transformation uses PySpark.

### Transformations

1. Read JSON input files.
2. Apply explicit data type conversions.
3. Remove invalid or incomplete records.
4. Deduplicate driver and lap records.
5. Filter invalid lap durations.
6. Write Parquet output.
7. Partition the output by year and session key.

### Data Quality

Silver validation checks the consistency and usability of the transformed datasets before Gold processing begins.

## 6. Gold Layer

**Purpose:** Create analytical datasets from cleaned Silver records.

The Silver-to-Gold transformation aggregates lap data by driver and session.

### Current Metrics

| Metric | Description |
|---|---|
| Best lap | Fastest valid recorded lap |
| Average lap | Average valid lap duration |
| Valid lap count | Number of valid laps |
| Best sector 1 | Fastest sector 1 |
| Best sector 2 | Fastest sector 2 |
| Best sector 3 | Fastest sector 3 |
| Best lap rank | Ranking based on best lap |

The output is stored as partitioned Parquet data.

## 7. Loading Gold Data into PostgreSQL

The Gold-to-PostgreSQL job loads the aggregated analytical dataset into `gold_driver_performance`.

The loading process uses:

- PySpark for reading Parquet.
- Psycopg for PostgreSQL connectivity.
- Batch operations for efficient loading.
- Upserts for repeatable execution.

## 8. Data Validation Strategy

Validation takes place at multiple stages.

| Stage | Validation |
|---|---|
| Ingestion | Confirms usable driver and lap records |
| Silver | Checks nulls, duplicates, invalid durations, sectors and references |
| Gold | Compares Parquet output with PostgreSQL |

This approach helps detect data quality issues before analytical results are exposed to the frontend.

## 9. Pipeline Observability

The `pipeline_runs` table records execution details.

Tracked metrics include:

- Pipeline status.
- Execution timestamps.
- Sessions synchronized.
- Drivers processed.
- Laps processed.
- Silver record counts.
- Gold record counts.
- Validation statuses.
- Error messages.

This provides a record of pipeline execution without requiring a separate monitoring data pipeline.

## 10. Spark Job Execution

Spark jobs run inside the persistent Spark worker container.

Airflow uses the Docker SDK to execute individual Python Spark job scripts inside that container.

This separates workflow orchestration from data processing.

## 11. Reprocessing and Idempotency

The current Silver transformation uses overwrite mode for its output datasets, allowing a session's Silver data to be rebuilt from Bronze snapshots.

The Gold-to-PostgreSQL loading process uses upserts to avoid duplicate analytical records for the same year, session, and driver.

Bronze snapshots are retained as source inputs for reprocessing.

## 12. Current Pipeline Scope

The current pipeline processes historical Formula 1 session, driver, and lap datasets.

It produces driver level performance analytics and sector metrics.

Detailed timestamped car telemetry and circuit coordinate datasets are not currently part of the pipeline.

These can be introduced as additional datasets and transformations in a future extension of the existing workflow.
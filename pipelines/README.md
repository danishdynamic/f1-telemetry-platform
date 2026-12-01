# Formula 1 Data Pipeline

This directory contains the Apache Airflow orchestration and PySpark processing jobs used to ingest, transform, validate, and load Formula 1 data.

The pipeline follows a **Bronze → Silver → Gold** architecture, with PostgreSQL acting as the final analytical storage layer.

## Architecture


```mermaid
flowchart TD
    subgraph Source["Data Source & Orchestration"]
        API["OpenF1 API"]
        Airflow["Apache Airflow DAG"]
    end

    subgraph Medallion["Medallion Lakehouse (PySpark)"]
        Bronze[("Bronze Layer<br/>Raw JSON Snapshots")]
        B2S["bronze_to_silver.py"]
        Silver[("Silver Layer<br/>Cleaned Parquet")]
        S2G["silver_to_gold.py"]
        Gold[("Gold Layer<br/>Aggregated Parquet")]
    end

    subgraph Warehouse["Serving Warehouse"]
        G2P["gold_to_postgres.py"]
        PG[("PostgreSQL")]
    end

    API --> Airflow
    Airflow --> Bronze
    Bronze --> B2S
    B2S --> Silver
    Silver --> S2G
    S2G --> Gold
    Gold --> G2P
    G2P --> PG
```

## Directory Structure

```text
pipelines/
│
├── airflow/
│   └── dags/
│       └── f1_race_ingestion.py
│
└── spark/
    └── jobs/
        ├── bronze_to_silver.py
        ├── validate_silver.py
        ├── silver_to_gold.py
        ├── gold_to_postgres.py
        ├── validate_gold.py
        └── pipeline_metrics.py
```

## Airflow DAG

The `f1_race_ingestion` DAG orchestrates the pipeline.

### Workflow Tasks

1. **start_pipeline_run** – Creates a pipeline execution record for observability.
2. **sync_sessions** – Fetches Formula 1 sessions from OpenF1.
3. **select_latest_race** – Selects the latest eligible 2025 race session.
4. **save_bronze_snapshot** – Retrieves and stores raw driver and lap JSON snapshots.
5. **ingest_drivers_and_laps** – Loads driver and lap records into PostgreSQL through the backend.
6. **validate_ingested_data** – Checks that ingestion produced usable records.
7. **bronze_to_silver** – Cleans and transforms raw JSON into Parquet.
8. **validate_silver_data** – Checks Silver data quality.
9. **silver_to_gold** – Aggregates driver performance metrics.
10. **gold_to_postgres** – Loads Gold analytics into PostgreSQL.
11. **validate_gold_data** – Compares Gold Parquet data with PostgreSQL.
12. **finalize_pipeline_run** – Records the final pipeline status and metrics.

## Data Layers

### 1. Bronze Layer

**Purpose:** Preserve raw data retrieved from the OpenF1 API.

- Stores raw JSON snapshots.
- Organizes files by year and session key.
- Retains source records before transformation.

Example:

```text
data/bronze/
└── year=2025/
    └── session_key=9839/
        ├── drivers_*.json
        └── laps_*.json
```

### 2. Silver Layer

**Purpose:** Clean and standardize the raw data.

The `bronze_to_silver.py` job:

- Reads Bronze JSON files.
- Casts columns into appropriate data types.
- Removes invalid or incomplete records.
- Removes duplicate driver and lap records.
- Filters invalid lap durations.
- Writes cleaned data in Parquet format.
- Partitions output by year and session key.

The `validate_silver.py` job checks:

- Record counts
- Null values
- Duplicate keys
- Invalid lap durations and sector values
- Driver references

### 3. Gold Layer

**Purpose:** Generate analytical datasets for dashboard consumption.

The `silver_to_gold.py` job calculates driver performance metrics, including:

- Best lap time
- Average lap time
- Valid lap count
- Best sector 1, sector 2, and sector 3
- Best lap ranking

The resulting dataset is stored as partitioned Parquet.

### 4. PostgreSQL Loading

The `gold_to_postgres.py` job:

- Reads Gold Parquet data.
- Connects to PostgreSQL.
- Performs batch inserts and upserts.
- Loads the `gold_driver_performance` analytical table.

The `validate_gold.py` job compares the Parquet dataset against PostgreSQL and checks for missing keys, unexpected records, and metric mismatches.

## Pipeline Observability

Pipeline execution details are stored in the `pipeline_runs` PostgreSQL table.

Tracked information includes:

- DAG run ID and status
- Year and session key
- Start and finish timestamps
- Sessions synchronized
- Drivers and laps processed
- Silver and Gold record counts
- Data validation statuses
- Error information

The `pipeline_metrics.py` job collects processing metrics from Silver and Gold datasets.

## Running the Pipeline

Run the services from the project root:

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.spark.yml \
  -f docker-compose.airflow.yml \
  up -d --build
```

Open the Airflow interface:

```text
http://localhost:8080
```

Locate and trigger the `f1_race_ingestion` DAG.

## Docker Execution Model

The Airflow container uses the Docker SDK to execute Spark jobs inside a persistent Spark worker container.

This keeps the Airflow and Spark execution environments separate while allowing the DAG to orchestrate Spark processing.

> [!WARNING]
> **Local Development Only — Docker Socket Security Risk**
>
> Mounting `/var/run/docker.sock` inside the Airflow container grants Airflow access to the host Docker daemon. This can provide effectively root equivalent control over the host.
>
> Do not use this configuration in shared, staging, or production environments.
>
> Safer alternatives include:
>
> - A restricted Docker socket proxy, such as `tecnativa/docker-socket-proxy`, with only the required operations enabled.
> - An `SSHOperator` connecting to a dedicated Spark worker.
> - A job submission API such as Apache Livy or a restricted REST wrapper.

## Technologies

- Apache Airflow
- Apache PySpark
- Python
- PostgreSQL
- Parquet
- Docker and Docker Compose
- OpenF1 API
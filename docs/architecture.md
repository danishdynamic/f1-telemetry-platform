# System Architecture

## 1. Overview

The Formula 1 Telemetry Data Engineering Platform is an end-to-end data engineering and analytics application built to collect, process, store, and visualize historical Formula 1 racing data.

The system uses a layered data architecture with Apache Airflow for workflow orchestration, Apache Spark for distributed data processing, PostgreSQL for structured analytical storage, and FastAPI and React for application access and visualization.

## 2. High-Level Architecture

```text
                  OpenF1 API
                      |
                      v
               Apache Airflow
                Orchestration
                      |
                      v
                Bronze Layer
                 Raw JSON
                      |
                      v
                 Apache Spark
                      |
                      v
                Silver Layer
              Cleaned Parquet
                      |
                      v
                 Apache Spark
                      |
                      v
                 Gold Layer
             Aggregated Parquet
                      |
                      v
                 PostgreSQL
                      |
                      v
                  FastAPI
                REST Services
                      |
                      v
                 React UI
                 Dashboard
```

## 3. System Components

### Data Source: OpenF1 API

OpenF1 provides the historical Formula 1 data used by the project.

Currently collected datasets include:

- Session metadata
- Driver information
- Lap information

### Workflow Orchestration: Apache Airflow

Airflow manages the end-to-end data pipeline.

Responsibilities:

- Synchronizing session information.
- Selecting the target race session.
- Coordinating data ingestion.
- Triggering Spark processing jobs.
- Executing data quality checks.
- Tracking pipeline execution status.

### Data Processing: Apache Spark

PySpark processes raw JSON records and transforms them into analytical datasets.

The processing architecture uses three data layers:

- Bronze: raw source data.
- Silver: cleaned and standardized data.
- Gold: aggregated analytical data.

### Storage: PostgreSQL

PostgreSQL stores structured application and analytical data.

It contains session, driver, lap, Gold analytics, and pipeline execution information.

### Backend: FastAPI

FastAPI exposes REST endpoints for the frontend and supports data ingestion and retrieval.

It provides access to:

- Formula 1 sessions.
- Driver information.
- Driver performance.
- Gold session summaries.
- Pipeline related application data where required.

### Frontend: React

The React application consumes the FastAPI endpoints and presents driver performance analytics through dashboard components, tables, metric cards, and charts.

## 4. Container Architecture

Docker Compose manages the local development environment.

| Service | Responsibility |
|---|---|
| PostgreSQL | Structured data storage |
| FastAPI | Backend REST API |
| Airflow Webserver | Workflow interface |
| Airflow Scheduler | DAG scheduling and execution |
| Spark Worker | PySpark job execution |

The Airflow container uses the Docker SDK to execute Spark jobs inside the persistent Spark worker container.

## 5. Service Communication

Services communicate over the Docker Compose network.

| Source | Destination | Address |
|---|---|---|
| Airflow | Backend | `backend:8000` |
| Backend | PostgreSQL | `postgres:5432` |
| Spark | PostgreSQL | `postgres:5432` |
| Host machine | Backend | `localhost:8000` |
| Host machine | PostgreSQL | `localhost:5433` |
| Host machine | Airflow | `localhost:8080` |

The React development server runs separately and accesses the backend through its configured API URL.

## 6. Data Flow

1. Airflow retrieves Formula 1 session information from OpenF1.
2. The DAG selects an eligible race session.
3. Raw driver and lap data are stored in the Bronze layer.
4. Driver and lap records are ingested into PostgreSQL through the backend.
5. Spark reads Bronze data and creates cleaned Silver datasets.
6. Silver data is validated.
7. Spark generates aggregated Gold analytics.
8. Gold Parquet data is loaded into PostgreSQL.
9. Gold data is validated against the database.
10. FastAPI exposes analytical results to the React dashboard.

## 7. Design Considerations

- Separate orchestration from data processing.
- Keep raw data separate from transformed datasets.
- Use Parquet for efficient analytical storage.
- Partition processed data by year and session key.
- Validate data before promoting it to downstream layers.
- Keep the frontend independent of direct database access.
- Use Docker Compose to simplify local development.

## 8. Current Scope

The current implementation focuses on historical Formula 1 session, driver, and lap data, including aggregated driver performance and sector analytics.

More detailed telemetry processing can be added as an extension of the existing architecture.
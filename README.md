# Formula 1 Telemetry Data Engineering Platform

An end to end Formula 1 data engineering and analytics project that collects historical racing data, processes it through a multi layer data pipeline, and exposes analytics through a React dashboard.

The project uses **OpenF1** as its data source, **Apache Airflow** for orchestration, **PySpark** for data transformation, **PostgreSQL** for analytical storage, and **FastAPI + React** for data access and visualization.

## Project Architecture

The platform follows a Bronze, Silver, and Gold data architecture.

```mermaid
flowchart TD
    subgraph Ingestion["Ingestion & Orchestration"]
        API["OpenF1 API"]
        Airflow["Apache Airflow<br/>Orchestration"]
    end

    subgraph Lakehouse["Medallion Data Lakehouse"]
        Bronze[("Bronze Layer<br/>Raw JSON Data")]
        SparkSilver["PySpark<br/>Clean & Normalize"]
        Silver[("Silver Layer<br/>Cleaned Parquet Data")]
        SparkGold["PySpark<br/>Aggregate & Model"]
        Gold[("Gold Layer<br/>Aggregated Analytics")]
    end

    subgraph Serving["Serving & Presentation"]
        PG[("PostgreSQL")]
        API_Srv["FastAPI"]
        UI["React Dashboard"]
    end

    API --> Airflow
    Airflow --> Bronze
    Bronze --> SparkSilver
    SparkSilver --> Silver
    Silver --> SparkGold
    SparkGold --> Gold
    Gold --> PG
    PG <--> API_Srv
    API_Srv <--> UI
```

## Technology Stack

| Category | Technology |
|---|---|
| Data Source | OpenF1 API |
| Orchestration | Apache Airflow |
| Data Processing | Apache PySpark |
| Storage | Parquet |
| Database | PostgreSQL |
| Backend | FastAPI, SQLAlchemy |
| Frontend | React, Vite |
| Data Visualization | Recharts |
| Containerization | Docker, Docker Compose |

## Pipeline Orchestration & ETL Execution - Airflow Ingestion and PySpark Processing

Apache Airflow orchestrates the end-to-end medallion workflow triggering OpenF1 ingestion, PySpark transformations across Bronze/Silver/Gold layers, and final loading into PostgreSQL.

**DAG Overview & Task Graph**
![Apache Airflow DAG overview showing ingestion and PySpark tasks](public/Airflow.png)

**PySpark Transformations & Warehouse Load**
- **Silver to Gold Aggregation:** Computes driver standings, lap averages, and sector splits in Parquet format.
  ![PySpark job transforming Silver Parquet data into Gold aggregations](public/Spark.png)
- **Gold to PostgreSQL Load:** Upserts validated analytical tables into PostgreSQL for low latency API queries.
  ![PostgreSQL load task transferring Gold layer tables](public/GoldToPostgres.png)

<details>
<summary><strong>View Full Task Execution Timeline</strong></summary>

![Complete Airflow task execution grid](public/tasks.png)

</details>

---

### Data Quality Gates

Automated validation checks run between medallion layers to catch schema drift, null lap times, and duplicate telemetry records before data reaches PostgreSQL.

![Data quality validation checks running within the pipeline](public/data_validation.png)

<details>
<summary><strong>View Validation Logs & Completed 10 Task Run</strong></summary>

**Validation Task Logs**
![Airflow task logs confirming passed data quality assertions](public/validatedata_logs.png)

**End-to-End 10-Task Pipeline Run**
![All ten Airflow pipeline and validation tasks marked successful](public/alltentask.png)

</details>

---

## Telemetry & Performance Dashboard

The React frontend queries the FastAPI service to render interactive race analytics, including driver rankings, fastest/average lap times, lap counts, time-gap comparisons, and sector breakdowns.

**Driver Rankings & Lap Summary**
![React dashboard showing driver performance rankings and lap time metrics](public/dashboard1.png)

**Sector Breakdown & Telemetry Comparison**
![React dashboard visualizing sector performance and driver time gaps](public/dashboard2.png)

## Project Structure

```text
Formula1_telemetry/
│
├── backend/                 # FastAPI application
├── frontend/                # React dashboard
├── pipelines/
│   ├── airflow/             # Airflow DAGs
│   └── spark/               # PySpark transformation jobs
│
├── data/
│   ├── bronze/              # Raw JSON snapshots
│   ├── silver/              # Cleaned Parquet data
│   └── gold/                # Aggregated Parquet data
│
├── sql/                     # Database SQL scripts
├── tests/                   # Tests and validation
├── scripts/                 # Utility scripts
├── docker/                  # Docker configurations
│
├── docker-compose.yml
├── docker-compose.airflow.yml
├── docker-compose.spark.yml
└── README.md
```

## Documentation

Explore the documentation for each component of the project:

| Documentation | Description |
|---|---|
| [Pipeline Documentation](pipelines/README.md) | Airflow DAG, PySpark jobs, Bronze/Silver/Gold layers and data validation |
| [Backend Documentation](backend/README.md) | FastAPI architecture, REST API endpoints and PostgreSQL integration |
| [Frontend Documentation](frontend/README.md) | React dashboard, components, charts and API integration |
| [Docker Documentation](docker/README.md) | Dockerfiles, Compose configuration, container networking and setup |
| [System Architecture](docs/architecture.md) | Overall project architecture and service communication |
| [Database Design](docs/data-model.md) | PostgreSQL tables, keys and data relationships |
| [Pipeline Design](docs/pipeline-design.md) | Detailed ingestion, transformation and validation workflow |

## Running the Project Locally

### Prerequisites

- Docker Desktop
- Docker Compose
- Git

### 1. Clone the repository

```bash
git clone <repository-url>
cd Formula1_telemetry
```

### 2. Configure environment variables

Create a `.env` file in the project root with the required PostgreSQL credentials and database configuration.

### 3. Start the services

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.spark.yml \
  -f docker-compose.airflow.yml \
  up -d --build
```

### 4. Access the applications

| Service | URL |
|---|---|
| React Dashboard | http://localhost:5173 |
| FastAPI | http://localhost:8000 |
| FastAPI Swagger Docs | http://localhost:8000/docs |
| Airflow UI | http://localhost:8080 |
| PostgreSQL | localhost:5433 |

The frontend development server may need to be started separately from the project root:

```bash
cd frontend
npm install
npm run dev
```

## Data Engineering Concepts Demonstrated

- API based data ingestion
- Workflow orchestration with Apache Airflow
- Multi layer data architecture (Bronze, Silver, Gold)
- Distributed data processing with PySpark
- Parquet based data storage
- Data cleaning, deduplication, and validation
- Analytical data modeling
- PostgreSQL integration
- REST API development
- Interactive data visualization
- Docker based development environments

## Current Scope

This project currently focuses on historical Formula 1 session, driver, and lap data, with aggregated driver performance analytics.

The architecture is designed to support further development of more detailed telemetry analysis.

## Security Note

This is a local development project. The Airflow configuration mounts the Docker socket to execute Spark jobs inside a separate container. This grants Airflow significant control over the host Docker daemon.

Do not deploy the current Docker socket configuration to shared or production environments without replacing it with a safer execution mechanism.

## License

This project is licensed under the MIT License. See the [LICENSE.md](LICENSE.md) file for details.
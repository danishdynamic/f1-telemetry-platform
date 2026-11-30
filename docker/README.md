# Docker Configuration

This directory contains the Dockerfiles used to build the custom Apache Airflow and Apache Spark images for the Formula 1 telemetry data engineering project.

The project uses Docker Compose to run the backend, PostgreSQL, Airflow, and Spark in isolated containers.

## Docker Images

| Image | Purpose |
|---|---|
| `f1-airflow:local` | Runs Airflow webserver and scheduler |
| `f1-spark:local` | Provides the PySpark execution environment |
| `postgres:16-alpine` | Runs the PostgreSQL database |
| Backend image | Runs the FastAPI application |

## Directory Structure

```text
docker/
├── airflow/
│   └── Dockerfile
└── spark/
    └── Dockerfile
```

## Airflow Image

Location: `docker/airflow/Dockerfile`

Based on Apache Airflow 2.11.2.

Additional dependencies include:

- Docker SDK for Python, used to execute Spark jobs inside the Spark worker container.
- Psycopg, used for PostgreSQL connectivity and pipeline observability.

## Spark Image

Location: `docker/spark/Dockerfile`

Based on Python 3.11 slim with Java 17.

Additional dependencies include:

- PySpark 3.5.5
- Psycopg binary driver
- Java 17 runtime

The Spark container runs as a persistent worker environment. Airflow submits individual Spark jobs to this container through the Docker SDK.

## Docker Compose Configuration

The project uses three Compose files:

| File | Responsibility |
|---|---|
| `docker-compose.yml` | PostgreSQL and backend services |
| `docker-compose.airflow.yml` | Airflow webserver and scheduler |
| `docker-compose.spark.yml` | Spark worker |

The files are combined to start the complete environment.

## Starting the Environment

Run from the repository root:

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.spark.yml \
  -f docker-compose.airflow.yml \
  up -d --build
```

## Stopping the Environment

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.spark.yml \
  -f docker-compose.airflow.yml \
  down
```

To rebuild images:

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.spark.yml \
  -f docker-compose.airflow.yml \
  up -d --build
```

To inspect running containers:

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.spark.yml \
  -f docker-compose.airflow.yml \
  ps
```

## Container Networking

Services communicate using Docker Compose service names rather than `localhost`.

For example:

- Backend connects to PostgreSQL using `postgres:5432`.
- Airflow connects to the backend using `backend:8000`.
- Spark connects to PostgreSQL using `postgres:5432`.

Host applications access PostgreSQL through port `5433` and the backend through port `8000`.

## Persistent Storage

The PostgreSQL database uses a Docker named volume to persist database records across container restarts.

The data directory is mounted into the relevant containers:

- Bronze: raw JSON snapshots.
- Silver: cleaned Parquet datasets.
- Gold: aggregated Parquet datasets.

## Security Considerations

**Local development only:** The Airflow container mounts the host Docker socket so it can execute jobs inside the Spark worker container.

Access to the Docker socket grants substantial control over the host Docker daemon. Do not use this configuration in production or shared environments without implementing a safer execution boundary.
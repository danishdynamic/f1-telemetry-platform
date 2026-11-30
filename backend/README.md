# Formula 1 Backend API

The backend is built with **FastAPI** and provides REST API endpoints for retrieving Formula 1 session data, driver information, lap performance, and Gold analytical results.

It acts as the connection between PostgreSQL and the React dashboard, while also supporting data ingestion from the OpenF1 API.

## Technology Stack

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Pydantic Settings
- HTTPX
- Psycopg

## Responsibilities

- Retrieve historical Formula 1 sessions from OpenF1.
- Synchronize driver and lap records.
- Store ingested data in PostgreSQL.
- Expose driver and session information through REST endpoints.
- Provide aggregated Gold analytics to the frontend.
- Support pipeline validation and observability.

## Project Structure

```text
backend/
│
├── app/
│   ├── main.py
│   ├── api/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   │   └── openf1.py
│   └── database/
│
├── requirements.txt
└── Dockerfile
```

*The structure above represents the intended application organization; adjust individual paths to match the current repository.*

## API Endpoints

All endpoints are prefixed with:

```text
/api/v1
```

### Sessions

| Method | Endpoint | Description |
|---|---|---|
| POST | `/sessions/sync?year=2025` | Synchronizes sessions from OpenF1 |
| GET | `/sessions?year=2025` | Retrieves sessions for a year |

### Drivers

| Method | Endpoint | Description |
|---|---|---|
| POST | `/drivers/sync?session_key={key}` | Synchronizes drivers for a session |
| GET | `/drivers?session_key={key}` | Retrieves session drivers |
| GET | `/drivers/performance?session_key={key}` | Retrieves driver performance data |

### Gold Analytics

| Method | Endpoint | Description |
|---|---|---|
| GET | `/gold/driver-performance?session_key={key}` | Retrieves aggregated driver performance |
| GET | `/gold/session-summary?session_key={key}` | Retrieves session-level summary metrics |

## Database Models

The backend uses SQLAlchemy models to interact with PostgreSQL.

Current core tables include:

- `sessions` – Formula 1 session metadata.
- `drivers` – Driver information for each session.
- `laps` – Recorded lap information.
- `gold_driver_performance` – Aggregated driver performance metrics.
- `pipeline_runs` – Pipeline execution and observability records.

The driver and lap tables use session-aware composite keys to identify records.

## OpenF1 Integration

The `openf1.py` service communicates with the OpenF1 API using HTTPX.

Current supported ingestion includes:

- Session metadata
- Driver information
- Lap data

The backend uses asynchronous HTTP requests for external API communication.

## Running Locally

The recommended development setup uses Docker Compose from the project root.

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.spark.yml \
  -f docker-compose.airflow.yml \
  up -d --build
```

The API is available at:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

## Configuration

The backend connects to PostgreSQL using environment variables supplied through Docker Compose.

Typical configuration includes:

```env
POSTGRES_DB=f1_analytics
POSTGRES_USER=f1_user
POSTGRES_PASSWORD=your_password
```

Inside Docker Compose, the backend connects to PostgreSQL using the service hostname and internal port, rather than `localhost`.

## API Documentation

FastAPI automatically generates interactive Swagger documentation, allowing endpoints to be explored and tested through the browser.

Visit `http://localhost:8000/docs` while the backend is running.
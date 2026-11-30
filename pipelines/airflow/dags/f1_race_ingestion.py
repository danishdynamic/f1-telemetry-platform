import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import docker
import pendulum
import psycopg
import requests
from airflow.decorators import dag, task
from airflow.operators.python import get_current_context
from airflow.utils.trigger_rule import TriggerRule


# Airflow containers reach FastAPI by its Compose service name.
API_BASE_URL = "http://backend:8000/api/v1"
YEAR = 2025


def _extract_list(payload, key: str) -> list:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        items = payload.get(key, [])
        return items if isinstance(items, list) else []
    return []


def get_pipeline_db():
    return psycopg.connect(
        host=os.environ["PIPELINE_DB_HOST"],
        port=os.environ["PIPELINE_DB_PORT"],
        dbname=os.environ["PIPELINE_DB_NAME"],
        user=os.environ["PIPELINE_DB_USER"],
        password=os.environ["PIPELINE_DB_PASSWORD"],
    )


def update_pipeline_session(run_id: str, year: int, session_key: int):
    with get_pipeline_db() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE pipeline_runs
                SET year = %s, session_key = %s
                WHERE run_id = %s
                """,
                (year, session_key, run_id),
            )


def _safe_count(cursor, query: str, params: tuple) -> int | None:
    try:
        cursor.execute(query, params)
        row = cursor.fetchone()
        return int(row[0]) if row and row[0] is not None else 0
    except Exception as exc:
        logging.warning("Count query skipped (%s): %s", query.strip(), exc)
        cursor.connection.rollback()
        return None


@dag(
    dag_id="f1_race_ingestion",
    description="Sync F1 sessions, save bronze snapshots, ingest drivers and laps, validate data, and run Spark Bronze->Silver->Gold",
    schedule=None,  # Run manually for now
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=2),
    },
    tags=["f1", "ingestion", "bronze", "spark"],
)
def f1_race_ingestion():

    @task
    def start_pipeline_run():
        context = get_current_context()
        run_id = context["dag_run"].run_id
        dag_id = context["dag"].dag_id

        with get_pipeline_db() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO pipeline_runs (
                        run_id,
                        dag_id,
                        year,
                        status
                    )
                    VALUES (%s, %s, %s, 'running')
                    ON CONFLICT (run_id) DO NOTHING
                    """,
                    (run_id, dag_id, YEAR),
                )

        logging.info("Pipeline run started: %s", run_id)

    @task
    def sync_sessions():
        response = requests.post(
            f"{API_BASE_URL}/sessions/sync",
            params={"year": YEAR},
            timeout=120,
        )
        response.raise_for_status()
        logging.info("Session sync response: %s", response.json())

    @task
    def select_latest_race():
        response = requests.get(
            f"{API_BASE_URL}/sessions",
            params={"year": YEAR},
            timeout=60,
        )
        response.raise_for_status()

        sessions = _extract_list(response.json(), "sessions")

        races = [
            session
            for session in sessions
            if session.get("session_type") == "Race"
            and not session.get("is_cancelled", session.get("cancelled", False))
        ]

        if not races:
            raise ValueError(f"No race sessions found for {YEAR}")

        # ISO date strings sort chronologically.
        latest_race = max(
            races,
            key=lambda session: session.get("date_start") or "",
        )

        session_key = latest_race["session_key"]

        context = get_current_context()
        update_pipeline_session(
            context["dag_run"].run_id,
            YEAR,
            session_key,
        )

        logging.info(
            "Selected race: %s, session_key=%s",
            latest_race.get("session_name"),
            session_key,
        )

        return session_key

    @task
    def save_bronze_snapshot(session_key: int):
        # Store raw API responses without modifying the records.
        bronze_dir = (
            Path("/opt/airflow/data/bronze")
            / f"year={YEAR}"
            / f"session_key={session_key}"
        )
        bronze_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

        endpoints = {
            "drivers": "drivers",
            "laps": "laps",
        }

        for filename, endpoint in endpoints.items():
            response = requests.get(
                f"https://api.openf1.org/v1/{endpoint}",
                params={"session_key": session_key},
                timeout=120,
            )
            response.raise_for_status()

            records = response.json()
            output_file = bronze_dir / f"{filename}_{timestamp}.json"

            with output_file.open("w", encoding="utf-8") as file:
                json.dump(records, file, indent=2)

            logging.info(
                "Saved %s raw records to %s",
                len(records),
                output_file,
            )

        return str(bronze_dir)

    @task
    def ingest_drivers_and_laps(session_key: int):
        response = requests.post(
            f"{API_BASE_URL}/drivers/sync",
            params={"session_key": session_key},
            timeout=300,
        )
        response.raise_for_status()

        result = response.json()
        logging.info("Driver/lap ingestion result: %s", result)

        return result

    @task
    def validate_ingested_data(session_key: int):
        # Confirm driver records were stored.
        drivers_response = requests.get(
            f"{API_BASE_URL}/drivers",
            params={"session_key": session_key},
            timeout=60,
        )
        drivers_response.raise_for_status()
        drivers = _extract_list(drivers_response.json(), "drivers")

        if not drivers:
            raise ValueError("Data quality failed: no drivers found")

        # Confirm lap-performance records were generated.
        performance_response = requests.get(
            f"{API_BASE_URL}/drivers/performance",
            params={"session_key": session_key},
            timeout=60,
        )
        performance_response.raise_for_status()
        performance = _extract_list(performance_response.json(), "drivers")

        if not performance:
            raise ValueError("Data quality failed: no performance data")

        logging.info(
            "Data quality passed: %s drivers, %s performance records",
            len(drivers),
            len(performance),
        )

        return {
            "drivers_checked": len(drivers),
            "performance_records_checked": len(performance),
        }

    @task
    def run_spark_job(
        job_name: str,
        year: int = None,
        session_key: int = None,
    ):
        client = docker.from_env()
        container = client.containers.get("f1-spark-worker")

        command = ["python", f"/opt/spark/jobs/{job_name}"]

        # Pass session parameters to jobs that need them.
        if year is not None and session_key is not None:
            command.extend([str(year), str(session_key)])

        result = container.exec_run(command, demux=True)

        stdout, stderr = result.output

        if stdout:
            logging.info(stdout.decode(errors="replace"))

        if stderr:
            logging.error(stderr.decode(errors="replace"))

        if result.exit_code != 0:
            raise RuntimeError(
                f"Spark job {job_name} failed with exit code "
                f"{result.exit_code}"
            )

        logging.info("Spark job completed: %s", job_name)

    @task(trigger_rule=TriggerRule.ALL_DONE)
    def finalize_pipeline_run(session_key: int = None):
        context = get_current_context()
        dag_run = context["dag_run"]
        run_id = dag_run.run_id

        task_instances = dag_run.get_task_instances()
        task_states = {
            ti.task_id: ti.state
            for ti in task_instances
            if ti.task_id != "finalize_pipeline_run"
        }

        failed_tasks = sorted(
            task_id
            for task_id, state in task_states.items()
            if state in ("failed", "upstream_failed")
        )
        status = "failed" if failed_tasks else "success"

        silver_driver_count = None
        silver_lap_count = None
        gold_count = None

        with get_pipeline_db() as connection:
            with connection.cursor() as cursor:
                if session_key is None:
                    cursor.execute(
                        "SELECT session_key FROM pipeline_runs WHERE run_id = %s",
                        (run_id,),
                    )
                    row = cursor.fetchone()
                    session_key = row[0] if row else None

                sessions_count = _safe_count(
                    cursor,
                    "SELECT COUNT(*) FROM sessions WHERE year = %s",
                    (YEAR,),
                )

                if session_key is not None:
                    drivers_count = _safe_count(
                        cursor,
                        "SELECT COUNT(*) FROM drivers WHERE session_key = %s",
                        (session_key,),
                    )
                    laps_count = _safe_count(
                        cursor,
                        "SELECT COUNT(*) FROM laps WHERE session_key = %s",
                        (session_key,),
                    )

                    try:
                        client = docker.from_env()
                        container = client.containers.get("f1-spark-worker")
                        result = container.exec_run(
                            [
                                "python",
                                "/opt/spark/jobs/pipeline_metrics.py",
                                str(YEAR),
                                str(session_key),
                            ],
                            demux=True,
                        )
                        stdout, stderr = result.output

                        if result.exit_code != 0:
                            raise RuntimeError(
                                f"Pipeline metrics failed: "
                                f"{(stderr or b'').decode(errors='replace')}"
                            )

                        output = (stdout or b"").decode(errors="replace")
                        logging.info("Spark metrics output:\n%s", output)

                        for line in output.splitlines():
                            if line.startswith("PIPELINE_METRICS="):
                                metrics = json.loads(line.split("=", 1)[1])
                                silver_driver_count = metrics["silver_driver_rows"]
                                silver_lap_count = metrics["silver_lap_rows"]
                                gold_count = metrics["gold_rows"]
                                break
                        else:
                            raise RuntimeError(
                                "PIPELINE_METRICS marker not found in Spark output"
                            )
                    except Exception as exc:
                        logging.warning(
                            "Unable to collect Spark pipeline metrics: %s",
                            exc,
                        )
                else:
                    drivers_count = None
                    laps_count = None

                silver_status = (
                    "passed"
                    if task_states.get("validate_silver_data") == "success"
                    else "failed"
                    if task_states.get("validate_silver_data")
                    in ("failed", "upstream_failed")
                    else None
                )
                gold_status = (
                    "passed"
                    if task_states.get("validate_gold_data") == "success"
                    else "failed"
                    if task_states.get("validate_gold_data")
                    in ("failed", "upstream_failed")
                    else None
                )
                error_message = (
                    "Failed tasks: " + ", ".join(failed_tasks)
                    if failed_tasks
                    else None
                )

                cursor.execute(
                    """
                    UPDATE pipeline_runs
                    SET
                        status = %s,
                        finished_at = NOW(),
                        sessions_synced = %s,
                        drivers_processed = %s,
                        laps_processed = %s,
                        silver_driver_rows = %s,
                        silver_lap_rows = %s,
                        gold_rows = %s,
                        silver_validation_status = %s,
                        gold_validation_status = %s,
                        error_message = %s
                    WHERE run_id = %s
                    """,
                    (
                        status,
                        sessions_count,
                        drivers_count,
                        laps_count,
                        silver_driver_count,
                        silver_lap_count,
                        gold_count,
                        silver_status,
                        gold_status,
                        error_message,
                        run_id,
                    ),
                )

        logging.info(
            "Pipeline run finalized: %s, status=%s",
            run_id,
            status,
        )

    pipeline_started = start_pipeline_run()
    sessions_synced = sync_sessions()
    race_session_key = select_latest_race()

    pipeline_started >> sessions_synced >> race_session_key

    bronze_snapshot = save_bronze_snapshot(race_session_key)
    ingestion_result = ingest_drivers_and_laps(race_session_key)
    quality_result = validate_ingested_data(race_session_key)

    race_session_key >> bronze_snapshot
    bronze_snapshot >> ingestion_result
    ingestion_result >> quality_result

    bronze_to_silver = run_spark_job.override(task_id="bronze_to_silver")(
        "bronze_to_silver.py"
    )
    silver_validation = run_spark_job.override(
        task_id="validate_silver_data"
    )(
        "validate_silver.py",
        YEAR,
        race_session_key,
    )
    silver_to_gold = run_spark_job.override(task_id="silver_to_gold")(
        "silver_to_gold.py"
    )
    gold_to_postgres = run_spark_job.override(task_id="gold_to_postgres")(
        "gold_to_postgres.py"
    )
    gold_validation = run_spark_job.override(
        task_id="validate_gold_data"
    )(
        "validate_gold.py",
        YEAR,
        race_session_key,
    )

    (
        quality_result
        >> bronze_to_silver
        >> silver_validation
        >> silver_to_gold
        >> gold_to_postgres
        >> gold_validation
    )

    gold_validation >> finalize_pipeline_run(race_session_key)


f1_race_ingestion()
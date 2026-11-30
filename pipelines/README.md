## Pipeline Scripts for Formula 1 Telemetry Data Processing

DAG now has ten tasks:

1. sync_sessions — Fetches F1 sessions from OpenF1.
2. select_latest_race — Selects the latest 2025 race session.
3. save_bronze_snapshot — Saves raw JSON snapshots.
4. ingest_drivers_and_laps — Loads driver and lap data into PostgreSQL.
5. validate_ingested_data — Checks that ingestion produced usable data.
6. bronze_to_silver — Cleans and transforms raw JSON into Parquet.
7. validate_silver_data — Checks that the silver data is valid.
8. silver_to_gold — Produces aggregated driver performance data.
9.  gold_to_postgres — Loads Gold analytics into PostgreSQL.
10. validate_gold_data — Checks that the gold data is valid.

 
> [!WARNING]
> **Local Development Only — Docker Socket Security Risk**
>
> Mounting `/var/run/docker.sock` inside the Airflow container (combined with `user: "50000:0"`) grants Airflow full control over the host's Docker daemon effectively giving any Airflow DAG **root equivalent privileges** on your host machine.
>
> Do **not** deploy this configuration to shared, staging, or production environments. For production use, replace Docker socket mounting with a safer isolation boundary such as:
> - A restricted **Docker socket proxy** (e.g., `tecnativa/docker-socket-proxy` limited to container `EXEC`)
> - **`SSHOperator`** connecting to a dedicated Spark worker container
> - A job submission API (e.g., **Apache Livy** or a lightweight REST wrapper)


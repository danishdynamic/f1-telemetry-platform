FROM apache/airflow:2.11.2

USER airflow

# Docker SDK executes jobs inside the Spark container; psycopg connects Airflow tasks to PostgreSQL.
RUN pip install --no-cache-dir \
    docker==7.1.0 \
    "psycopg[binary]==3.2.6"
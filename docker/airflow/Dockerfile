
FROM apache/airflow:2.11.2

USER airflow

# Docker SDK lets Airflow execute jobs inside the Spark container.
RUN pip install --no-cache-dir docker==7.1.0

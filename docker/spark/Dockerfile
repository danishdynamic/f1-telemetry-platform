FROM python:3.11-slim-bookworm

# Spark 3.5.5 officially supports Java 17 (available in Debian bookworm).
RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-17-jre-headless && \
    rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH="${JAVA_HOME}/bin:${PATH}"

# Install PySpark and the PostgreSQL driver.
RUN pip install --no-cache-dir pyspark==3.5.5 psycopg[binary]

WORKDIR /opt/spark

# Keep the worker alive so Airflow can execute jobs inside it.
CMD ["sh", "-c", "tail -f /dev/null"]
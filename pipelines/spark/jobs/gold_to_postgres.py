
import os

import psycopg
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


GOLD_PATH = "/data/gold/driver_performance"

spark = (
    SparkSession.builder
    .appName("F1-Gold-To-Postgres")
    .master("local[*]")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")


# Read Gold Parquet and recover partition columns from paths.
gold_df = (
    spark.read
    .option("basePath", GOLD_PATH)
    .parquet(f"{GOLD_PATH}/year=*/session_key=*")
)

# Match the PostgreSQL column types.
gold_df = gold_df.select(
    F.col("year").cast("int"),
    F.col("session_key").cast("long"),
    F.col("driver_number").cast("int"),
    F.col("best_lap_seconds").cast("double"),
    F.col("average_lap_seconds").cast("double"),
    F.col("valid_lap_count").cast("long"),
    F.col("best_sector_1").cast("double"),
    F.col("best_sector_2").cast("double"),
    F.col("best_sector_3").cast("double"),
    F.col("best_lap_rank").cast("int"),
)

# Remove records missing required key fields.
gold_df = gold_df.filter(
    F.col("year").isNotNull()
    & F.col("session_key").isNotNull()
    & F.col("driver_number").isNotNull()
    & F.col("valid_lap_count").isNotNull()
    & F.col("best_lap_rank").isNotNull()
)

connection_string = (
    f"host={os.environ['GOLD_DB_HOST']} "
    f"port={os.environ['GOLD_DB_PORT']} "
    f"dbname={os.environ['POSTGRES_DB']} "
    f"user={os.environ['POSTGRES_USER']} "
    f"password={os.environ['POSTGRES_PASSWORD']}"
)

insert_sql = """
    INSERT INTO gold_driver_performance (
        year,
        session_key,
        driver_number,
        best_lap_seconds,
        average_lap_seconds,
        valid_lap_count,
        best_sector_1,
        best_sector_2,
        best_sector_3,
        best_lap_rank
    )
    VALUES (
        %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s
    )
    ON CONFLICT (year, session_key, driver_number)
    DO UPDATE SET
        best_lap_seconds = EXCLUDED.best_lap_seconds,
        average_lap_seconds = EXCLUDED.average_lap_seconds,
        valid_lap_count = EXCLUDED.valid_lap_count,
        best_sector_1 = EXCLUDED.best_sector_1,
        best_sector_2 = EXCLUDED.best_sector_2,
        best_sector_3 = EXCLUDED.best_sector_3,
        best_lap_rank = EXCLUDED.best_lap_rank;
"""

batch_size = 1000
batch = []
loaded_count = 0

with psycopg.connect(connection_string) as connection:
    with connection.cursor() as cursor:

        # Stream records from Spark rather than collecting all rows.
        for row in gold_df.toLocalIterator():
            batch.append(tuple(row))

            if len(batch) >= batch_size:
                cursor.executemany(insert_sql, batch)
                loaded_count += len(batch)
                batch.clear()

        # Write any remaining records.
        if batch:
            cursor.executemany(insert_sql, batch)
            loaded_count += len(batch)

    connection.commit()

print(f"Gold records loaded into PostgreSQL: {loaded_count}")

spark.stop()

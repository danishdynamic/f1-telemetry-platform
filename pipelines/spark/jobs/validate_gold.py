
import math
import os
import sys

import psycopg
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


FLOAT_COLUMNS = [
    "best_lap_seconds",
    "average_lap_seconds",
    "best_sector_1",
    "best_sector_2",
    "best_sector_3",
]

INTEGER_COLUMNS = [
    "valid_lap_count",
    "best_lap_rank",
]


def values_match(left, right, column):
    # Treat two null values as equal.
    if left is None or right is None:
        return left is None and right is None

    if column in FLOAT_COLUMNS:
        return math.isclose(
            float(left),
            float(right),
            rel_tol=1e-7,
            abs_tol=1e-6,
        )

    return int(left) == int(right)


def main():
    if len(sys.argv) != 3:
        raise ValueError(
            "Usage: validate_gold.py <year> <session_key>"
        )

    year = int(sys.argv[1])
    session_key = int(sys.argv[2])

    spark = (
        SparkSession.builder
        .appName("F1-Gold-Validation")
        .master("local[*]")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    try:
        # Read only the requested session from Gold Parquet.
        parquet_path = "/data/gold/driver_performance"

        parquet_df = (
            spark.read.parquet(parquet_path)
            .filter(
                (F.col("year") == year)
                & (F.col("session_key") == session_key)
            )
        )

        columns = [
            "year",
            "session_key",
            "driver_number",
            *FLOAT_COLUMNS,
            *INTEGER_COLUMNS,
        ]

        parquet_rows = [
            row.asDict()
            for row in parquet_df.select(*columns).collect()
        ]

    finally:
        spark.stop()

    if not parquet_rows:
        raise ValueError(
            f"No Gold Parquet records found for "
            f"year={year}, session_key={session_key}"
        )

    # Index Parquet records by their composite primary key.
    parquet_data = {
        (
            int(row["year"]),
            int(row["session_key"]),
            int(row["driver_number"]),
        ): row
        for row in parquet_rows
    }

    # Read the matching PostgreSQL Gold records.
    connection = psycopg.connect(
        host=os.environ["GOLD_DB_HOST"],
        port=os.environ.get("GOLD_DB_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    year,
                    session_key,
                    driver_number,
                    best_lap_seconds,
                    average_lap_seconds,
                    best_sector_1,
                    best_sector_2,
                    best_sector_3,
                    valid_lap_count,
                    best_lap_rank
                FROM gold_driver_performance
                WHERE year = %s AND session_key = %s
                """,
                (year, session_key),
            )

            postgres_rows = cursor.fetchall()

    finally:
        connection.close()

    postgres_data = {
        (int(row[0]), int(row[1]), int(row[2])): dict(
            zip(columns, row)
        )
        for row in postgres_rows
    }

    # Compare record keys and counts.
    parquet_keys = set(parquet_data)
    postgres_keys = set(postgres_data)

    missing_keys = parquet_keys - postgres_keys
    unexpected_keys = postgres_keys - parquet_keys

    mismatches = []

    # Compare every metric for records with matching keys.
    for key in parquet_keys & postgres_keys:
        for column in FLOAT_COLUMNS + INTEGER_COLUMNS:
            if not values_match(
                parquet_data[key][column],
                postgres_data[key][column],
                column,
            ):
                mismatches.append((key, column))

    print(f"Year: {year}")
    print(f"Session key: {session_key}")
    print(f"Parquet rows: {len(parquet_data)}")
    print(f"PostgreSQL rows: {len(postgres_data)}")
    print(f"Missing PostgreSQL keys: {len(missing_keys)}")
    print(f"Unexpected PostgreSQL keys: {len(unexpected_keys)}")
    print(f"Metric mismatches: {len(mismatches)}")

    if missing_keys or unexpected_keys or mismatches:
        raise ValueError(
            "Gold validation failed. "
            f"Missing keys: {list(missing_keys)[:5]}; "
            f"Unexpected keys: {list(unexpected_keys)[:5]}; "
            f"Metric mismatches: {mismatches[:5]}"
        )

    print("Gold validation passed successfully.")


if __name__ == "__main__":
    main()

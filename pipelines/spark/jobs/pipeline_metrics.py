
import json
import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def main():
    year = int(sys.argv[1])
    session_key = int(sys.argv[2])

    spark = (
        SparkSession.builder
        .appName("F1-Pipeline-Metrics")
        .master("local[*]")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("ERROR")

    try:
        def get_count(path):
            return (
                spark.read.parquet(path)
                .filter(
                    (F.col("year") == year)
                    & (F.col("session_key") == session_key)
                )
                .count()
            )

        metrics = {
            "silver_driver_rows": get_count(
                "/data/silver/drivers"
            ),
            "silver_lap_rows": get_count(
                "/data/silver/laps"
            ),
            "gold_rows": get_count(
                "/data/gold/driver_performance"
            ),
        }

        print("PIPELINE_METRICS=" + json.dumps(metrics))

    finally:
        spark.stop()


if __name__ == "__main__":
    main()

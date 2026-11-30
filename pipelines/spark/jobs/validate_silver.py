
import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def count_rows(df):
    return df.count()


def count_duplicate_keys(df, keys):
    return (
        df.groupBy(*keys)
        .count()
        .filter(F.col("count") > 1)
        .count()
    )


def main():
    if len(sys.argv) != 3:
        raise ValueError(
            "Usage: validate_silver.py <year> <session_key>"
        )

    year = int(sys.argv[1])
    session_key = int(sys.argv[2])

    spark = (
        SparkSession.builder
        .appName("F1-Silver-Validation")
        .master("local[*]")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    try:
        # Read the selected session from both Silver datasets.
        drivers = (
            spark.read.parquet("/data/silver/drivers")
            .filter(
                (F.col("year") == year)
                & (F.col("session_key") == session_key)
            )
        )

        laps = (
            spark.read.parquet("/data/silver/laps")
            .filter(
                (F.col("year") == year)
                & (F.col("session_key") == session_key)
            )
        )

        # 1. Driver checks.
        driver_count = count_rows(drivers)

        null_driver_numbers = drivers.filter(
            F.col("driver_number").isNull()
        ).count()

        duplicate_driver_keys = count_duplicate_keys(
            drivers,
            ["year", "session_key", "driver_number"],
        )

        # 2. Lap identifier checks.
        lap_count = count_rows(laps)

        null_lap_identifiers = laps.filter(
            F.col("driver_number").isNull()
            | F.col("lap_number").isNull()
        ).count()

        duplicate_lap_keys = count_duplicate_keys(
            laps,
            ["year", "session_key", "driver_number", "lap_number"],
        )

        # 3. Lap duration checks.
        invalid_lap_durations = laps.filter(
            F.col("lap_duration").isNull()
            | (F.col("lap_duration") <= 0)
        ).count()

        # 4. Sector duration checks.
        sector_columns = [
            "duration_sector_1",
            "duration_sector_2",
            "duration_sector_3",
        ]

        invalid_sector_durations = 0

        for column in sector_columns:
            if column in laps.columns:
                sector_value = F.col(column).cast("double")

                invalid_sector_durations += laps.filter(
                    sector_value.isNotNull()
                    & (
                        (sector_value <= 0)
                        | F.isnan(sector_value)
                    )
                ).count()

        # 5. Every lap must reference a driver in the same session.
        valid_driver_keys = (
            drivers
            .filter(F.col("driver_number").isNotNull())
            .select("year", "session_key", "driver_number")
            .dropDuplicates()
        )

        lap_driver_keys = (
            laps
            .filter(F.col("driver_number").isNotNull())
            .select("year", "session_key", "driver_number")
            .dropDuplicates()
        )

        missing_driver_references = (
            lap_driver_keys
            .join(
                valid_driver_keys,
                on=["year", "session_key", "driver_number"],
                how="left_anti",
            )
            .count()
        )

        results = {
            "driver_rows": driver_count,
            "lap_rows": lap_count,
            "null_driver_numbers": null_driver_numbers,
            "duplicate_driver_keys": duplicate_driver_keys,
            "null_lap_identifiers": null_lap_identifiers,
            "duplicate_lap_keys": duplicate_lap_keys,
            "invalid_lap_durations": invalid_lap_durations,
            "invalid_sector_durations": invalid_sector_durations,
            "missing_driver_references": missing_driver_references,
        }

        print(f"Year: {year}")
        print(f"Session key: {session_key}")

        for name, value in results.items():
            print(f"{name}: {value}")

        # Empty datasets should also fail validation.
        failures = {
            name: value
            for name, value in results.items()
            if name not in ("driver_rows", "lap_rows") and value > 0
        }

        if driver_count == 0:
            failures["driver_rows"] = driver_count

        if lap_count == 0:
            failures["lap_rows"] = lap_count

        if failures:
            raise ValueError(
                f"Silver validation failed: {failures}"
            )

        print("Silver validation passed successfully.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()

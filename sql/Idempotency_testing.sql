SELECT 'sessions' AS table_name, COUNT(*) AS total
FROM sessions

UNION ALL

SELECT 'drivers', COUNT(*)
FROM drivers

UNION ALL

SELECT 'laps', COUNT(*)
FROM laps

UNION ALL

SELECT 'gold_driver_performance', COUNT(*)
FROM gold_driver_performance
WHERE year = 2025 AND session_key = 9839;

-- Parquet idempotency test in dockerized environment
-- This test checks if the Parquet files generated from the above queries are consistent across multiple runs.
-- docker exec f1-spark-worker python -c "from pyspark.sql import SparkSession; s=SparkSession.builder.master('local[*]').appName('check-counts').getOrCreate(); paths=['/data/silver/drivers','/data/silver/laps','/data/gold/driver_performance']; [(print(p, s.read.parquet(p).filter('year = 2025 AND session_key = 9839').count())) for p in paths]; s.stop()"
--  to check if duplicate records are being generated in the Parquet files or database, run the above command multiple times and compare the output counts. If the counts remain consistent across runs, it indicates that the Parquet files are idempotent and no duplicates are being created.
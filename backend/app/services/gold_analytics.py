
from sqlalchemy import text
from sqlalchemy.orm import Session


def get_driver_performance(db: Session, session_key: int):
    query = text("""
        SELECT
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
        FROM gold_driver_performance
        WHERE session_key = :session_key
        ORDER BY best_lap_rank ASC
    """)

    result = db.execute(
        query,
        {"session_key": session_key},
    )

    return [dict(row) for row in result.mappings().all()]


def get_session_summary(db: Session, session_key: int):
    query = text("""
        SELECT
            COUNT(DISTINCT driver_number) AS total_drivers,
            SUM(valid_lap_count) AS total_valid_laps,
            MIN(best_lap_seconds) AS fastest_lap,
            AVG(average_lap_seconds) AS average_driver_lap,
            MIN(best_sector_1) AS fastest_sector_1,
            MIN(best_sector_2) AS fastest_sector_2,
            MIN(best_sector_3) AS fastest_sector_3
        FROM gold_driver_performance
        WHERE session_key = :session_key
    """)

    result = db.execute(
        query,
        {"session_key": session_key},
    ).mappings().one()

    return dict(result)



from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.gold_analytics import (
    get_driver_performance,
    get_session_summary,
)

router = APIRouter(
    prefix="/api/v1/gold",
    tags=["Gold Analytics"],
)


@router.get("/driver-performance")
def driver_performance(
    session_key: int,
    db: Session = Depends(get_db),
):
    return get_driver_performance(db, session_key)


@router.get("/session-summary")
def session_summary(
    session_key: int,
    db: Session = Depends(get_db),
):
    return get_session_summary(db, session_key)


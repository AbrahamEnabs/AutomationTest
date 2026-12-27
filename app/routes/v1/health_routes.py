from datetime import datetime, timezone

from fastapi import APIRouter, status
from sqlalchemy import text

from app.database.connection import engine


router = APIRouter(
    prefix="/health",
    tags=["System Health"]
)


@router.get("/", status_code=status.HTTP_200_OK)
def health_check():
    return {
        "status": "healthy",
        "application": "ReconX",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get("/database")
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception:
        return {
            "status": "unhealthy",
            "database": "disconnected"
        }


@router.get("/ready")
def readiness_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "application": "ReconX"
        }

    except Exception:
        return {
            "status": "not_ready",
            "application": "ReconX"
        }
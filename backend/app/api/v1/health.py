"""Health and readiness probe endpoints."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.database import get_db, ping_database

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return service liveness, version, and database connectivity status."""
    settings = get_settings()
    db_ok = False
    try:
        db_ok = ping_database(db)
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "database": "connected" if db_ok else "unavailable",
        "timestamp": datetime.now(UTC).isoformat(),
    }

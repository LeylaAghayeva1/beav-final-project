"""GET /api/v1/health: used by scripts/healthcheck_monitor.py ("3 failed checks in a row" alert)."""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ...core.config import settings
from ...core.database import get_db
from ...core.errors import success

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return success({"status": "ok", "database": "ok",
                    "ai": "openrouter" if settings.ai_enabled else "rules only (no API key)"})

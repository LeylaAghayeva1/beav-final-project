"""Database connection (SQLAlchemy). SQLite by default, PostgreSQL via DATABASE_URL."""
from datetime import datetime, timezone

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

_is_sqlite = settings.database_url.startswith("sqlite")
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
    pool_pre_ping=True,
)

if _is_sqlite:
    @event.listens_for(engine, "connect")
    def _sqlite_foreign_keys(dbapi_conn, _):
        # SQLite ignores ON DELETE CASCADE unless this is switched on
        dbapi_conn.execute("PRAGMA foreign_keys=ON")


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class of every table in app/models."""


def utcnow() -> datetime:
    """Current UTC time without tzinfo (SQLite does not store time zones)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_db():
    """FastAPI dependency: one database session per request, always closed at the end."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create missing tables. (Existing tables are not changed: use `python -m app.seed --reset`.)"""
    from .. import models  # noqa: F401  (importing registers the tables on Base)

    Base.metadata.create_all(bind=engine)

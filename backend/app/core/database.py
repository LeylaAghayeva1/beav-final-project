"""Database connection (SQLAlchemy). SQLite by default, PostgreSQL via DATABASE_URL."""
from datetime import datetime, timezone

from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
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


MIGRATIONS_DIR = Path(__file__).resolve().parent.parent.parent / "migrations"


def _alembic_config(connection):
    from alembic.config import Config

    cfg = Config()
    cfg.set_main_option("script_location", str(MIGRATIONS_DIR))
    cfg.attributes["connection"] = connection  # use our engine (see migrations/env.py)
    return cfg


def init_db() -> None:
    """Bring the database schema up to date with Alembic migrations (`alembic upgrade head`).

    - Empty database          -> all tables are created by the migrations.
    - Existing beav database  -> only the migrations it hasn't had yet are applied; data is kept.
    - Older database created before we had migrations (tables but no alembic_version table)
                              -> it is marked as being at the first migration ("stamped"),
                                 then newer migrations are applied. Its data is kept.
    Demo data is a separate step: `python -m app.seed` (or `--reset` to start over).
    """
    from alembic import command

    tables = set(inspect(engine).get_table_names())
    with engine.begin() as connection:
        cfg = _alembic_config(connection)
        if "users" in tables and "alembic_version" not in tables:
            command.stamp(cfg, FIRST_REVISION)
        elif "alembic_version" in tables and "users" not in tables:
            connection.execute(text("DROP TABLE alembic_version"))  # leftover from deleted tables
        command.upgrade(cfg, "head")


def drop_everything() -> None:
    """Delete all tables, including Alembic's version table (used by `python -m app.seed --reset`)."""
    from .. import models  # noqa: F401

    Base.metadata.drop_all(bind=engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS alembic_version"))


FIRST_REVISION = "0001"  # the schema that existed before migrations were added

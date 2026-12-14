"""Alembic environment: connects Alembic to beav's settings and tables.

- The database URL comes from app/core/config.py (DATABASE_URL in backend/.env).
- The tables come from app/models (Base.metadata), so `alembic revision --autogenerate`
  compares the database with our models.
- render_as_batch=True lets SQLite change existing tables (SQLite can't ALTER most things,
  so Alembic copies the table instead).
- When the app runs migrations itself (app/core/database.py), it passes its own connection.
"""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app import models  # noqa: F401  (importing registers every table on Base.metadata)
from app.core.config import settings
from app.core.database import Base

config = context.config
target_metadata = Base.metadata
given_connection = config.attributes.get("connection")

# Use alembic.ini's logging only when run from the command line (don't change the app's logging)
if config.config_file_name and given_connection is None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def _configure(**kwargs) -> None:
    context.configure(target_metadata=target_metadata, render_as_batch=True, compare_type=True, **kwargs)


def run_migrations_offline() -> None:
    """`alembic upgrade head --sql`: print the SQL instead of running it."""
    _configure(url=settings.database_url, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    if given_connection is not None:
        _configure(connection=given_connection)
        with context.begin_transaction():
            context.run_migrations()
        return
    engine = engine_from_config({"sqlalchemy.url": settings.database_url}, prefix="sqlalchemy.",
                                poolclass=pool.NullPool)
    with engine.connect() as connection:
        _configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

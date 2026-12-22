"""SQLAlchemy engine, session factory, and safe in-place schema creation/migration."""
from __future__ import annotations

import logging
from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .config import settings

log = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


def _engine_kwargs(url: str) -> dict:
    if url.startswith("sqlite"):
        kwargs: dict = {"connect_args": {"check_same_thread": False}}
        if ":memory:" in url or url in ("sqlite://", "sqlite:///:memory:"):
            kwargs["poolclass"] = StaticPool
        return kwargs
    return {"pool_pre_ping": True}


engine = create_engine(settings.database_url, **_engine_kwargs(settings.database_url))
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Columns that may be missing on older volumes. Types are portable across SQLite and Postgres.
_EXPECTED_COLUMNS: dict[str, dict[str, str]] = {
    "users": {
        "id": "INTEGER",
        "email": "VARCHAR(255)",
        "name": "VARCHAR(120)",
        "password_hash": "VARCHAR(255)",
        "theme_preference": "VARCHAR(40)",
        "default_location": "VARCHAR(120)",
        "recovery_email": "VARCHAR(255)",
        "recovery_email_verified": "BOOLEAN",
        "two_factor_enabled": "BOOLEAN",
        "created_at": "TIMESTAMP",
    },
    "auth_otps": {
        "id": "INTEGER",
        "user_id": "INTEGER",
        "purpose": "VARCHAR(40)",
        "target_email": "VARCHAR(255)",
        "code_hash": "VARCHAR(255)",
        "expires_at": "TIMESTAMP",
        "attempts": "INTEGER",
        "consumed_at": "TIMESTAMP",
        "created_at": "TIMESTAMP",
    },
    "analysis_runs": {
        "id": "VARCHAR(40)",
        "user_id": "INTEGER",
        "query": "VARCHAR(300)",
        "translated_query": "VARCHAR(300)",
        "language": "VARCHAR(20)",
        "category": "VARCHAR(20)",
        "location": "VARCHAR(120)",
        "payload_json": "TEXT",
        "best_pick_title": "VARCHAR(300)",
        "best_pick_price": "FLOAT",
        "listings_count": "INTEGER",
        "created_at": "TIMESTAMP",
    },
    "shortlist_items": {
        "id": "INTEGER",
        "user_id": "INTEGER",
        "title": "VARCHAR(300)",
        "platform": "VARCHAR(40)",
        "price": "FLOAT",
        "rating": "FLOAT",
        "reviews_count": "INTEGER",
        "url": "TEXT",
        "category": "VARCHAR(20)",
        "target_price": "FLOAT",
        "notes": "TEXT",
        "source": "VARCHAR(20)",
        "created_at": "TIMESTAMP",
    },
}


def _add_missing_columns() -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    dialect = engine.dialect.name
    with engine.begin() as conn:
        for table, columns in _EXPECTED_COLUMNS.items():
            if table not in existing_tables:
                continue
            present = {c["name"] for c in inspector.get_columns(table)}
            for name, coltype in columns.items():
                if name in present:
                    continue
                ddl_type = coltype
                if dialect == "postgresql" and coltype == "BOOLEAN":
                    ddl_type = "BOOLEAN DEFAULT FALSE"
                elif dialect == "sqlite" and coltype == "BOOLEAN":
                    ddl_type = "INTEGER DEFAULT 0"
                log.info("Adding missing column %s.%s", table, name)
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl_type}"))


def init_db() -> None:
    """Create tables if needed, then add any missing columns so old volumes keep working."""
    from . import models  # noqa: F401  — register mappers

    if settings.database_url.startswith("sqlite") and ":///" in settings.database_url:
        path = settings.database_url.split("sqlite:///")[-1]
        if path and path != ":memory:":
            from pathlib import Path
            Path(path).parent.mkdir(parents=True, exist_ok=True)

    Base.metadata.create_all(bind=engine)
    _add_missing_columns()

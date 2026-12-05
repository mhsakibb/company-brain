"""Database engine, session management, schema init, and health checks."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.models import Base


@lru_cache
def get_engine(database_url: str | None = None) -> Engine:
    """Create or return cached SQLAlchemy engine."""
    url = database_url or get_settings().database_url
    return create_engine(url, pool_pre_ping=True)


def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    """Return a SQLAlchemy session factory bound to the active engine."""
    engine = get_engine(database_url)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped database session."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def init_db(engine: Engine | None = None) -> None:
    """Create tables and PostgreSQL full-text search GIN index if needed."""
    target_engine = engine or get_engine()
    Base.metadata.create_all(bind=target_engine)

    if target_engine.dialect.name == "postgresql":
        with target_engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE chunks ADD COLUMN IF NOT EXISTS "
                    "search_vector tsvector GENERATED ALWAYS AS "
                    "(to_tsvector('english', coalesce(heading, '') || ' ' || text)) "
                    "STORED"
                )
            )
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_chunks_search_vector "
                    "ON chunks USING GIN (search_vector)"
                )
            )


def check_postgres(settings: Settings) -> tuple[bool, str]:
    """Verify PostgreSQL connectivity using a lightweight SELECT 1 query."""
    try:
        engine = get_engine(settings.database_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "ok"
    except SQLAlchemyError as exc:
        return False, str(exc)


def check_qdrant(settings: Settings) -> tuple[bool, str]:
    """Verify Qdrant HTTP readiness endpoint."""
    try:
        with httpx.Client(timeout=3.0) as client:
            response = client.get(f"{settings.qdrant_url.rstrip('/')}/readyz")
            if response.status_code == 200:
                return True, "ok"
            return False, f"status={response.status_code}"
    except httpx.RequestError as exc:
        return False, str(exc)


def check_docling(settings: Settings) -> tuple[bool, str]:
    """Verify docling-serve HTTP health endpoint."""
    try:
        with httpx.Client(timeout=3.0) as client:
            response = client.get(f"{settings.docling_url.rstrip('/')}/health")
            if response.status_code == 200:
                return True, "ok"
            return False, f"status={response.status_code}"
    except httpx.RequestError as exc:
        return False, str(exc)

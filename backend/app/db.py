"""Database and vector-store health helpers."""

from __future__ import annotations

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.config import Settings


def check_postgres(settings: Settings) -> tuple[bool, str]:
    """Verify PostgreSQL connectivity using a lightweight SELECT 1 query."""
    try:
        engine = create_engine(settings.database_url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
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

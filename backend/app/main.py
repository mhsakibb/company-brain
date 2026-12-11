"""Company Brain FastAPI application entrypoint."""

from __future__ import annotations

import json
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.db import check_docling, check_postgres, check_qdrant, init_db
from app.routes_ask import router as ask_router
from app.routes_auth import router as auth_router
from app.routes_documents import router as documents_router
from app.routes_ops import router as ops_router
from app.routes_search import router as search_router
from app.routes_sync import router as sync_router

settings = get_settings()

logging.basicConfig(level=settings.log_level, format="%(message)s")
logger = logging.getLogger("company_brain")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize relational tables and indexes when PostgreSQL is ready."""
    try:
        init_db()
    except SQLAlchemyError as exc:
        logger.warning(json.dumps({"event": "init_db_skipped", "detail": str(exc)}))
    yield


app = FastAPI(
    title="Company Brain API",
    version="2.0.0",
    description="Enterprise Agentic RAG backend for Company Brain.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(sync_router)
app.include_router(search_router)
app.include_router(ask_router)
app.include_router(ops_router)


@app.middleware("http")
async def structured_json_log_middleware(request: Request, call_next):
    """Emit one structured JSON log line per request to stdout."""
    trace_id = str(uuid.uuid4())
    start = time.perf_counter()
    error_code = None

    try:
        response = await call_next(request)
        if response.status_code >= 400:
            error_code = response.status_code
        return response
    except Exception:
        error_code = 500
        raise
    finally:
        latency_ms = int((time.perf_counter() - start) * 1000)
        log_record = {
            "trace_id": trace_id,
            "method": request.method,
            "path": request.url.path,
            "latency_ms": latency_ms,
            "provider": settings.provider,
            "error_code": error_code,
        }
        logger.info(json.dumps(log_record))


@app.get("/")
def root() -> dict[str, str]:
    """Return basic service metadata."""
    return {
        "service": "company-brain-api",
        "version": "2.0.0",
        "provider": settings.provider,
    }


@app.get("/health")
def health() -> dict[str, object]:
    """Report API, PostgreSQL, Qdrant, and Docling health."""
    pg_ok, pg_detail = check_postgres(settings)
    qdrant_ok, qdrant_detail = check_qdrant(settings)
    docling_ok, docling_detail = check_docling(settings)
    overall = "ok" if (pg_ok and qdrant_ok) else "degraded"

    return {
        "status": overall,
        "provider": settings.provider,
        "embedding_provider": settings.embedding_provider,
        "services": {
            "postgres": {"ok": pg_ok, "detail": pg_detail},
            "qdrant": {"ok": qdrant_ok, "detail": qdrant_detail},
            "docling": {"ok": docling_ok, "detail": docling_detail},
        },
    }

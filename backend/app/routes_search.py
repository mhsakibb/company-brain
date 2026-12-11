"""Hybrid retrieval (/search) and vector backfill (/search/reindex) routes."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import Settings, get_settings
from app.db import get_db
from app.llm_client import LLMClient, LLMClientError
from app.models import Chunk, Document, User
from app.retrieval import hybrid_search
from app.schemas import ReindexResponse, SearchResponse, SearchResultItem
from app.vector_store import QdrantVectorStore, VectorStoreError

router = APIRouter(prefix="/search", tags=["search"])


def _parse_date_from(raw: str | None) -> datetime | None:
    if not raw or not raw.strip():
        return None
    try:
        parsed = datetime.fromisoformat(raw.strip())
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid date_from format. Use YYYY-MM-DD or ISO-8601.",
        ) from exc


@router.get("", response_model=SearchResponse)
def search_documents(
    q: str = Query(..., min_length=1, description="Search query text"),
    k: int = Query(default=5, ge=1, le=20, description="Max results to return"),
    mime: str | None = Query(default=None, description="Filter by MIME type"),
    source: str | None = Query(
        default=None, description="Filter by source_type: drive | fixture | upload"
    ),
    owner: str | None = Query(default=None, description="Optional owner_id filter"),
    date_from: str | None = Query(
        default=None, description="Optional lower date bound (YYYY-MM-DD)"
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SearchResponse:
    """Run ACL-filtered hybrid search (Qdrant + PostgreSQL FTS merged with RRF)."""
    parsed_date = _parse_date_from(date_from)
    candidates = hybrid_search(
        db=db,
        query=q,
        user_id=current_user.id,
        top_k=k,
        mime=mime,
        source_type=source,
        owner_id=owner,
        date_from=parsed_date,
        settings=settings,
    )

    items = [
        SearchResultItem(
            doc=c.doc_title,
            doc_id=c.doc_id,
            chunk_id=c.chunk_id,
            page=c.page,
            heading=c.heading,
            snippet=c.snippet,
            score=c.score,
            source_type=c.source_type,
            mime=c.mime,
            matched_by=c.matched_by,
        )
        for c in candidates
    ]

    return SearchResponse(
        query=q,
        total=len(items),
        retrieval_mode="hybrid_rrf",
        results=items,
    )


@router.post("/reindex", response_model=ReindexResponse)
def reindex_user_vectors(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ReindexResponse:
    """Embed and upsert existing PostgreSQL chunks for the current user to Qdrant."""
    docs = (
        db.execute(
            select(Document).where(
                Document.owner_id == current_user.id,
                Document.status == "ready",
            )
        )
        .scalars()
        .all()
    )

    store = QdrantVectorStore(settings=settings)
    llm_client = LLMClient(settings=settings)

    docs_processed = 0
    total_chunks = 0
    total_cache_hits = 0
    total_api_embedded = 0

    for doc in docs:
        chunks = (
            db.execute(
                select(Chunk)
                .where(Chunk.document_id == doc.id)
                .order_by(Chunk.page.asc(), Chunk.id.asc())
            )
            .scalars()
            .all()
        )
        if not chunks:
            continue

        try:
            stats = store.upsert_document_chunks(
                db=db,
                document=doc,
                chunks=list(chunks),
                llm_client=llm_client,
            )
            db.commit()
        except (VectorStoreError, LLMClientError) as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Vector reindex failed on '{doc.title}': {exc}",
            ) from exc

        docs_processed += 1
        total_chunks += stats.total_chunks
        total_cache_hits += stats.cache_hits
        total_api_embedded += stats.api_embedded

    return ReindexResponse(
        documents_processed=docs_processed,
        chunks_indexed=total_chunks,
        cache_hits=total_cache_hits,
        api_embedded=total_api_embedded,
    )

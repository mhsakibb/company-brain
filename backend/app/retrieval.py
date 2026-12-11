"""Hybrid retrieval: Qdrant dense search + PostgreSQL FTS merged with RRF."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.llm_client import LLMClient, LLMClientError
from app.models import Chunk, Document
from app.vector_store import QdrantVectorStore, VectorStoreError


@dataclass
class RetrievalCandidate:
    """Normalized chunk hit from either dense or keyword retrieval."""

    chunk_id: str
    doc_id: str
    doc_title: str
    page: int
    heading: str
    snippet: str
    source_type: str
    mime: str
    score: float = 0.0
    matched_by: list[str] = field(default_factory=list)


def _tokenize_query(query: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]{2,}", query.lower())
    return list(dict.fromkeys(tokens))


def _passes_metadata_filters(
    *,
    doc_owner_id: str,
    doc_acl: list[str],
    doc_mime: str,
    doc_source: str,
    doc_updated: datetime,
    user_id: str,
    mime: str | None = None,
    source_type: str | None = None,
    owner_id: str | None = None,
    date_from: datetime | None = None,
) -> bool:
    if doc_owner_id != user_id and user_id not in doc_acl:
        return False
    if mime and doc_mime != mime:
        return False
    if source_type and doc_source != source_type:
        return False
    if owner_id and doc_owner_id != owner_id:
        return False
    if date_from:
        updated_utc = (
            doc_updated.replace(tzinfo=timezone.utc)
            if doc_updated.tzinfo is None
            else doc_updated
        )
        if updated_utc < date_from:
            return False
    return True


def keyword_search_chunks(
    *,
    db: Session,
    query: str,
    user_id: str,
    limit: int = 10,
    mime: str | None = None,
    source_type: str | None = None,
    owner_id: str | None = None,
    date_from: datetime | None = None,
) -> list[RetrievalCandidate]:
    """Run ACL-filtered keyword search (PostgreSQL FTS or portable fallback)."""
    cleaned = query.strip()
    if not cleaned:
        return []

    dialect = db.bind.dialect.name if db.bind is not None else "sqlite"

    if dialect == "postgresql":
        ts_query = func.plainto_tsquery("english", cleaned)
        ts_rank = func.ts_rank(text("chunks.search_vector"), ts_query)
        stmt = (
            select(Chunk, Document, ts_rank.label("rank"))
            .join(Document, Chunk.document_id == Document.id)
            .where(Document.status == "ready")
            .where(text("chunks.search_vector @@ plainto_tsquery('english', :q)"))
            .params(q=cleaned)
            .order_by(ts_rank.desc())
            .limit(limit * 3)
        )
        rows = db.execute(stmt).all()

        results: list[RetrievalCandidate] = []
        for chunk, doc, rank in rows:
            if not _passes_metadata_filters(
                doc_owner_id=doc.owner_id,
                doc_acl=list(doc.acl or []),
                doc_mime=doc.mime,
                doc_source=doc.source_type,
                doc_updated=doc.updated_at,
                user_id=user_id,
                mime=mime,
                source_type=source_type,
                owner_id=owner_id,
                date_from=date_from,
            ):
                continue
            results.append(
                RetrievalCandidate(
                    chunk_id=chunk.id,
                    doc_id=doc.id,
                    doc_title=doc.title,
                    page=chunk.page,
                    heading=chunk.heading,
                    snippet=chunk.text[:450],
                    source_type=doc.source_type,
                    mime=doc.mime,
                    score=float(rank or 0.0),
                    matched_by=["keyword"],
                )
            )
            if len(results) >= limit:
                return results
        if results:
            return results

    # Portable token/substring fallback (used for SQLite tests & exact codes)
    tokens = _tokenize_query(cleaned)
    if not tokens:
        return []

    rows = db.execute(
        select(Chunk, Document)
        .join(Document, Chunk.document_id == Document.id)
        .where(Document.status == "ready")
    ).all()

    scored: list[tuple[float, RetrievalCandidate]] = []
    for chunk, doc in rows:
        if not _passes_metadata_filters(
            doc_owner_id=doc.owner_id,
            doc_acl=list(doc.acl or []),
            doc_mime=doc.mime,
            doc_source=doc.source_type,
            doc_updated=doc.updated_at,
            user_id=user_id,
            mime=mime,
            source_type=source_type,
            owner_id=owner_id,
            date_from=date_from,
        ):
            continue

        haystack = f"{doc.title} {chunk.heading} {chunk.text}".lower()
        hits = sum(1 for token in tokens if token in haystack)
        if hits == 0:
            continue

        score = float(hits) / len(tokens)
        scored.append(
            (
                score,
                RetrievalCandidate(
                    chunk_id=chunk.id,
                    doc_id=doc.id,
                    doc_title=doc.title,
                    page=chunk.page,
                    heading=chunk.heading,
                    snippet=chunk.text[:450],
                    source_type=doc.source_type,
                    mime=doc.mime,
                    score=score,
                    matched_by=["keyword"],
                ),
            )
        )

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def dense_search_chunks(
    *,
    query: str,
    user_id: str,
    limit: int = 10,
    mime: str | None = None,
    source_type: str | None = None,
    owner_id: str | None = None,
    date_from: datetime | None = None,
    llm_client: LLMClient | None = None,
    vector_store: QdrantVectorStore | None = None,
    settings: Settings | None = None,
) -> list[RetrievalCandidate]:
    """Run ACL-filtered dense vector search in Qdrant."""
    cfg = settings or get_settings()
    client = llm_client or LLMClient(settings=cfg)
    store = vector_store or QdrantVectorStore(settings=cfg)

    try:
        vectors = client.embed([query])
    except LLMClientError:
        return []

    if not vectors or not vectors[0]:
        return []

    try:
        raw_hits = store.search_vectors(
            query_vector=vectors[0],
            user_id=user_id,
            limit=limit * 2,
            mime=mime,
            source_type=source_type,
            owner_id=owner_id,
        )
    except VectorStoreError:
        return []

    results: list[RetrievalCandidate] = []
    for hit in raw_hits:
        payload = hit.get("payload") or {}
        if date_from and payload.get("updated_at"):
            try:
                updated_dt = datetime.fromisoformat(str(payload["updated_at"]))
                if updated_dt.tzinfo is None:
                    updated_dt = updated_dt.replace(tzinfo=timezone.utc)
                if updated_dt < date_from:
                    continue
            except ValueError:
                pass

        results.append(
            RetrievalCandidate(
                chunk_id=str(payload.get("chunk_id") or hit.get("id")),
                doc_id=str(payload.get("document_id") or ""),
                doc_title=str(payload.get("doc_title") or ""),
                page=int(payload.get("page") or 1),
                heading=str(payload.get("heading") or ""),
                snippet=str(payload.get("snippet") or ""),
                source_type=str(payload.get("source_type") or ""),
                mime=str(payload.get("mime") or ""),
                score=float(hit.get("score") or 0.0),
                matched_by=["dense"],
            )
        )
        if len(results) >= limit:
            break

    return results


def reciprocal_rank_fusion(
    result_lists: list[list[RetrievalCandidate]],
    rrf_k: int = 60,
) -> list[RetrievalCandidate]:
    """Merge ranked retrieval lists using Reciprocal Rank Fusion (Cormack 2009)."""
    scores: dict[str, float] = {}
    merged: dict[str, RetrievalCandidate] = {}

    for candidates in result_lists:
        for rank, candidate in enumerate(candidates, start=1):
            cid = candidate.chunk_id
            scores[cid] = scores.get(cid, 0.0) + (1.0 / (rrf_k + rank))

            if cid not in merged:
                merged[cid] = RetrievalCandidate(
                    chunk_id=candidate.chunk_id,
                    doc_id=candidate.doc_id,
                    doc_title=candidate.doc_title,
                    page=candidate.page,
                    heading=candidate.heading,
                    snippet=candidate.snippet,
                    source_type=candidate.source_type,
                    mime=candidate.mime,
                    score=0.0,
                    matched_by=list(candidate.matched_by),
                )
            else:
                for method in candidate.matched_by:
                    if method not in merged[cid].matched_by:
                        merged[cid].matched_by.append(method)

    ranked = sorted(
        merged.values(),
        key=lambda item: scores[item.chunk_id],
        reverse=True,
    )
    for item in ranked:
        item.score = round(scores[item.chunk_id], 6)
    return ranked


def hybrid_search(
    *,
    db: Session,
    query: str,
    user_id: str,
    top_k: int = 5,
    mime: str | None = None,
    source_type: str | None = None,
    owner_id: str | None = None,
    date_from: datetime | None = None,
    llm_client: LLMClient | None = None,
    vector_store: QdrantVectorStore | None = None,
    settings: Settings | None = None,
) -> list[RetrievalCandidate]:
    """Run dense + keyword search and merge with RRF."""
    fetch_limit = max(top_k * 2, 10)

    dense_hits = dense_search_chunks(
        query=query,
        user_id=user_id,
        limit=fetch_limit,
        mime=mime,
        source_type=source_type,
        owner_id=owner_id,
        date_from=date_from,
        llm_client=llm_client,
        vector_store=vector_store,
        settings=settings,
    )
    keyword_hits = keyword_search_chunks(
        db=db,
        query=query,
        user_id=user_id,
        limit=fetch_limit,
        mime=mime,
        source_type=source_type,
        owner_id=owner_id,
        date_from=date_from,
    )

    fused = reciprocal_rank_fusion([dense_hits, keyword_hits])
    return fused[:top_k]

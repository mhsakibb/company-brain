"""Batch embedding cache and Qdrant HTTP vector store with ACL filtering."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.llm_client import LLMClient
from app.models import Chunk, Document, EmbeddingCache


class VectorStoreError(RuntimeError):
    """Raised when Qdrant vector operations fail."""


@dataclass(frozen=True)
class EmbedBatchStats:
    """Counts of cached vs freshly computed embeddings."""

    total_chunks: int
    cache_hits: int
    api_embedded: int


def _embed_model_tag(settings: Settings) -> str:
    if settings.embedding_provider == "gemini":
        return f"gemini:{settings.gemini_embed_model}"
    return "local:all-MiniLM-L6-v2"


def compute_embedding_hash(text: str, model_tag: str) -> str:
    """Compute SHA-256 cache key combining embedding model and chunk text."""
    payload = f"{model_tag}\n{text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def qdrant_point_id(chunk_id: str) -> str:
    """Convert any chunk_id string to a deterministic UUID for Qdrant."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"company-brain:{chunk_id}"))


def embed_texts_with_cache(
    *,
    db: Session,
    texts: list[str],
    llm_client: LLMClient | None = None,
    settings: Settings | None = None,
    batch_size: int = 20,
) -> tuple[list[list[float]], EmbedBatchStats]:
    """Return embedding vectors using EmbeddingCache first, batching misses."""
    if not texts:
        return [], EmbedBatchStats(total_chunks=0, cache_hits=0, api_embedded=0)

    cfg = settings or get_settings()
    client = llm_client or LLMClient(settings=cfg)
    model_tag = _embed_model_tag(cfg)
    hashes = [compute_embedding_hash(t, model_tag) for t in texts]

    existing_rows = (
        db.execute(
            select(EmbeddingCache).where(EmbeddingCache.content_hash.in_(hashes))
        )
        .scalars()
        .all()
    )
    cached_by_hash: dict[str, list[float]] = {
        row.content_hash: list(row.vector_json) for row in existing_rows
    }

    missing_pairs: list[tuple[str, str]] = []
    seen_missing: set[str] = set()
    for content_hash, text in zip(hashes, texts):
        if content_hash not in cached_by_hash and content_hash not in seen_missing:
            missing_pairs.append((content_hash, text))
            seen_missing.add(content_hash)

    api_embedded = 0
    for start in range(0, len(missing_pairs), batch_size):
        batch = missing_pairs[start : start + batch_size]
        batch_texts = [item[1] for item in batch]
        vectors = client.embed(batch_texts)
        if len(vectors) != len(batch):
            raise VectorStoreError(
                f"Embedding count mismatch: expected {len(batch)}, got {len(vectors)}"
            )

        for (content_hash, _), vector in zip(batch, vectors):
            cached_by_hash[content_hash] = vector
            db.add(
                EmbeddingCache(
                    content_hash=content_hash,
                    model=model_tag,
                    vector_json=vector,
                )
            )
            api_embedded += 1
        db.flush()

    ordered_vectors = [cached_by_hash[h] for h in hashes]
    stats = EmbedBatchStats(
        total_chunks=len(texts),
        cache_hits=len(texts) - api_embedded,
        api_embedded=api_embedded,
    )
    return ordered_vectors, stats


class QdrantVectorStore:
    """Lightweight HTTP wrapper around Qdrant collections and filtered search."""

    def __init__(
        self,
        settings: Settings | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout_seconds: float = 20.0,
    ) -> None:
        self.settings = settings or get_settings()
        self.base_url = self.settings.qdrant_url.rstrip("/")
        self.collection = self.settings.qdrant_collection
        self.transport = transport
        self.timeout_seconds = timeout_seconds

    def ensure_collection(self, vector_size: int) -> None:
        """Create Qdrant collection and payload indexes if they do not exist."""
        try:
            with httpx.Client(
                timeout=self.timeout_seconds, transport=self.transport
            ) as client:
                check = client.get(f"{self.base_url}/collections/{self.collection}")
                if check.status_code == 200:
                    return

                create = client.put(
                    f"{self.base_url}/collections/{self.collection}",
                    json={
                        "vectors": {
                            "size": vector_size,
                            "distance": "Cosine",
                        }
                    },
                )
                create.raise_for_status()

                for field_name in ("owner_id", "acl", "mime", "source_type"):
                    idx_resp = client.put(
                        f"{self.base_url}/collections/{self.collection}/index",
                        json={"field_name": field_name, "field_schema": "keyword"},
                    )
                    idx_resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise VectorStoreError(
                f"Failed to initialize Qdrant collection '{self.collection}': {exc}"
            ) from exc

    def upsert_document_chunks(
        self,
        *,
        db: Session,
        document: Document,
        chunks: list[Chunk],
        llm_client: LLMClient | None = None,
    ) -> EmbedBatchStats:
        """Embed chunks with caching and upsert points + ACL payload to Qdrant."""
        if not chunks:
            return EmbedBatchStats(total_chunks=0, cache_hits=0, api_embedded=0)

        vectors, stats = embed_texts_with_cache(
            db=db,
            texts=[chunk.text for chunk in chunks],
            llm_client=llm_client,
            settings=self.settings,
        )
        self.ensure_collection(len(vectors[0]))

        points = []
        updated_iso = document.updated_at.isoformat()
        for chunk, vector in zip(chunks, vectors):
            points.append(
                {
                    "id": qdrant_point_id(chunk.id),
                    "vector": vector,
                    "payload": {
                        "chunk_id": chunk.id,
                        "document_id": document.id,
                        "doc_title": document.title,
                        "page": chunk.page,
                        "heading": chunk.heading,
                        "snippet": chunk.text[:450],
                        "owner_id": document.owner_id,
                        "acl": list(document.acl or [document.owner_id]),
                        "mime": document.mime,
                        "source_type": document.source_type,
                        "path": document.path,
                        "updated_at": updated_iso,
                    },
                }
            )

        try:
            with httpx.Client(
                timeout=self.timeout_seconds, transport=self.transport
            ) as client:
                resp = client.put(
                    f"{self.base_url}/collections/{self.collection}/points",
                    params={"wait": "true"},
                    json={"points": points},
                )
                resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise VectorStoreError(f"Qdrant upsert failed: {exc}") from exc

        return stats

    def search_vectors(
        self,
        *,
        query_vector: list[float],
        user_id: str,
        limit: int = 10,
        mime: str | None = None,
        source_type: str | None = None,
        owner_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Run ACL-filtered dense vector search in Qdrant."""
        must_clauses: list[dict[str, Any]] = [
            {
                "should": [
                    {"key": "owner_id", "match": {"value": user_id}},
                    {"key": "acl", "match": {"value": user_id}},
                ]
            }
        ]
        if mime:
            must_clauses.append({"key": "mime", "match": {"value": mime}})
        if source_type:
            must_clauses.append(
                {"key": "source_type", "match": {"value": source_type}}
            )
        if owner_id:
            must_clauses.append({"key": "owner_id", "match": {"value": owner_id}})

        try:
            with httpx.Client(
                timeout=self.timeout_seconds, transport=self.transport
            ) as client:
                resp = client.post(
                    f"{self.base_url}/collections/{self.collection}/points/search",
                    json={
                        "vector": query_vector,
                        "limit": limit,
                        "with_payload": True,
                        "filter": {"must": must_clauses},
                    },
                )
                if resp.status_code == 404:
                    return []
                resp.raise_for_status()
                return list(resp.json().get("result") or [])
        except httpx.HTTPError as exc:
            raise VectorStoreError(f"Qdrant search failed: {exc}") from exc

"""Unit tests for Step 5: embedding cache, Qdrant ACL filter, RRF, and /search."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi import Response
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.auth import get_current_user
from app.config import Settings
from app.docling_client import ExtractedBlock, ExtractedDocument
from app.ingestion import ingest_bytes
from app.models import Base
from app.retrieval import (
    RetrievalCandidate,
    hybrid_search,
    reciprocal_rank_fusion,
)
from app.routes_auth import register
from app.routes_search import search_documents
from app.schemas import RegisterRequest
from app.vector_store import QdrantVectorStore, embed_texts_with_cache


@pytest.fixture()
def db_session() -> Session:
    """Provide an isolated in-memory SQLite session for each test."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_embedding_cache_avoids_duplicate_api_calls(db_session: Session) -> None:
    """Second call with identical text must hit cache and make zero API calls."""
    mock_llm = MagicMock()
    mock_llm.embed.return_value = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
    settings = Settings(embedding_provider="gemini", gemini_embed_model="test-embed")

    vectors_1, stats_1 = embed_texts_with_cache(
        db=db_session,
        texts=["chunk one", "chunk two"],
        llm_client=mock_llm,
        settings=settings,
    )
    db_session.commit()

    assert stats_1.api_embedded == 2
    assert stats_1.cache_hits == 0
    assert mock_llm.embed.call_count == 1
    assert vectors_1 == [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]

    vectors_2, stats_2 = embed_texts_with_cache(
        db=db_session,
        texts=["chunk one", "chunk two"],
        llm_client=mock_llm,
        settings=settings,
    )
    assert stats_2.api_embedded == 0
    assert stats_2.cache_hits == 2
    assert mock_llm.embed.call_count == 1
    assert vectors_2 == vectors_1


def test_reciprocal_rank_fusion_merges_and_boosts_overlap() -> None:
    """Items appearing in both dense and keyword lists must rank highest."""
    dense = [
        RetrievalCandidate(
            chunk_id="c1",
            doc_id="d1",
            doc_title="Doc 1",
            page=1,
            heading="H1",
            snippet="A",
            source_type="drive",
            mime="application/pdf",
            matched_by=["dense"],
        ),
        RetrievalCandidate(
            chunk_id="c2",
            doc_id="d2",
            doc_title="Doc 2",
            page=4,
            heading="H2",
            snippet="B",
            source_type="drive",
            mime="application/pdf",
            matched_by=["dense"],
        ),
    ]
    keyword = [
        RetrievalCandidate(
            chunk_id="c2",
            doc_id="d2",
            doc_title="Doc 2",
            page=4,
            heading="H2",
            snippet="B",
            source_type="drive",
            mime="application/pdf",
            matched_by=["keyword"],
        ),
        RetrievalCandidate(
            chunk_id="c3",
            doc_id="d3",
            doc_title="Doc 3",
            page=2,
            heading="H3",
            snippet="C",
            source_type="upload",
            mime="text/plain",
            matched_by=["keyword"],
        ),
    ]

    fused = reciprocal_rank_fusion([dense, keyword], rrf_k=60)
    assert fused[0].chunk_id == "c2"
    assert set(fused[0].matched_by) == {"dense", "keyword"}
    assert fused[0].score > fused[1].score


def test_qdrant_vector_store_sends_pre_llm_acl_filter() -> None:
    """Qdrant search_vectors must enforce owner_id/acl filter inside Qdrant."""
    captured_body: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_body
        if request.url.path.endswith("/points/search"):
            captured_body = json.loads(request.content.decode("utf-8"))
            return httpx.Response(
                200,
                json={
                    "result": [
                        {
                            "id": "pt-1",
                            "score": 0.91,
                            "payload": {
                                "chunk_id": "c-travel",
                                "document_id": "d-travel",
                                "doc_title": "Travel Policy",
                                "page": 4,
                                "heading": "Limits",
                                "snippet": "USD 1,200 per trip.",
                                "source_type": "drive",
                                "mime": "application/pdf",
                            },
                        }
                    ]
                },
            )
        raise AssertionError(f"Unexpected path: {request.url.path}")

    store = QdrantVectorStore(
        settings=Settings(qdrant_url="http://qdrant:6333"),
        transport=httpx.MockTransport(handler),
    )
    hits = store.search_vectors(
        query_vector=[0.1, 0.2, 0.3],
        user_id="user-123",
        mime="application/pdf",
        limit=5,
    )

    assert len(hits) == 1
    must_filters = captured_body["filter"]["must"]
    assert {"should": [{"key": "owner_id", "match": {"value": "user-123"}}, {"key": "acl", "match": {"value": "user-123"}}]} in must_filters  # noqa: E501
    assert {"key": "mime", "match": {"value": "application/pdf"}} in must_filters


def test_hybrid_search_and_endpoint_isolate_users(db_session: Session) -> None:
    """User A gets matching page/snippet; User B gets zero results (no leaks)."""
    settings = Settings(secret_key="step5-secret")
    reg_a = register(
        payload=RegisterRequest(
            name="User A", email="a_search@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=settings,
    )
    reg_b = register(
        payload=RegisterRequest(
            name="User B", email="b_search@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=settings,
    )
    user_a = get_current_user(
        token=reg_a.access_token, db=db_session, settings=settings
    )
    user_b = get_current_user(
        token=reg_b.access_token, db=db_session, settings=settings
    )

    mock_docling = MagicMock()
    mock_docling.convert_bytes.return_value = ExtractedDocument(
        pages=4,
        blocks=[
            ExtractedBlock(
                page=4,
                heading="International Travel",
                text="The reimbursement limit is USD 1,200 per trip.",
            )
        ],
    )

    ingest_bytes(
        db=db_session,
        owner=user_a,
        filename="travel_policy.pdf",
        file_bytes=b"%PDF-1.4 travel bytes",
        source_type="drive",
        docling_client=mock_docling,
        index_vectors=False,
    )

    # User A finds page 4 via keyword/hybrid retrieval
    res_a = search_documents(
        q="international travel limit",
        k=5,
        mime="application/pdf",
        source="drive",
        owner=None,
        date_from=None,
        current_user=user_a,
        db=db_session,
        settings=settings,
    )
    assert res_a.total == 1
    assert res_a.results[0].page == 4
    assert "USD 1,200" in res_a.results[0].snippet

    # User B must receive zero results for User A's document
    res_b = hybrid_search(
        db=db_session,
        query="international travel limit",
        user_id=user_b.id,
        top_k=5,
        settings=settings,
    )
    assert res_b == []

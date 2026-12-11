"""Unit tests for Step 6: LangGraph /ask, citation verification, ACL, and MCP."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi import Response
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.ask_agent import run_ask_agent
from app.auth import get_current_user
from app.config import Settings
from app.docling_client import ExtractedBlock, ExtractedDocument
from app.ingestion import ingest_bytes
from app.llm_client import ChatResult, LLMClientError
from app.mcp_client import McpToolResult
from app.models import Base, QueryLog
from app.routes_auth import register
from app.schemas import RegisterRequest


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


def _seed_user_with_travel_doc(db: Session, settings: Settings, email: str):
    reg = register(
        payload=RegisterRequest(
            name="Test User", email=email, password="password123"
        ),
        response=Response(),
        db=db,
        settings=settings,
    )
    user = get_current_user(token=reg.access_token, db=db, settings=settings)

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
        db=db,
        owner=user,
        filename="travel_policy.pdf",
        file_bytes=b"%PDF-1.4 travel bytes",
        source_type="drive",
        docling_client=mock_docling,
        index_vectors=False,
    )
    return user


def test_ask_grounded_answer_rejects_hallucinated_citations_and_logs(
    db_session: Session,
) -> None:
    """/ask must keep valid [1] citation, strip invalid [99], and log telemetry."""
    settings = Settings(secret_key="step6-secret", mcp_fetch_enabled=False)
    user = _seed_user_with_travel_doc(db_session, settings, "ask_a@northwind.example")

    mock_llm = MagicMock()
    mock_llm.embed.side_effect = LLMClientError("skip dense in sqlite test")
    mock_llm.chat.return_value = ChatResult(
        text="The international limit is USD 1,200 per trip [1] [99].",
        provider="gemini",
        model="gemini-3.5-flash-lite",
        tokens=120,
        latency_ms=350,
    )

    resp = run_ask_agent(
        db=db_session,
        user_id=user.id,
        question="What is the international travel limit?",
        llm_client=mock_llm,
        settings=settings,
    )

    assert resp.status == "grounded"
    assert "[99]" not in resp.answer
    assert len(resp.citations) == 1
    assert resp.citations[0].page == 4
    assert "USD 1,200" in resp.citations[0].snippet

    logs = db_session.execute(select(QueryLog)).scalars().all()
    assert len(logs) == 1
    assert logs[0].citation_count == 1
    assert logs[0].tokens == 120


def test_ask_refusal_and_cross_user_no_access(db_session: Session) -> None:
    """/ask must refuse unknown questions and return 'No access' on ACL misses."""
    settings = Settings(secret_key="step6-secret", mcp_fetch_enabled=False)
    _seed_user_with_travel_doc(db_session, settings, "owner_a@northwind.example")

    reg_b = register(
        payload=RegisterRequest(
            name="User B", email="user_b@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=settings,
    )
    user_b = get_current_user(
        token=reg_b.access_token, db=db_session, settings=settings
    )

    mock_llm = MagicMock()
    mock_llm.embed.side_effect = LLMClientError("skip dense")

    # User B asks about User A's private travel policy -> No access
    acl_resp = run_ask_agent(
        db=db_session,
        user_id=user_b.id,
        question="international travel reimbursement limit",
        llm_client=mock_llm,
        settings=settings,
    )
    assert acl_resp.status == "no_access"
    assert "No access" in acl_resp.answer
    assert acl_resp.citations == []

    # User B asks completely unanswerable question -> I do not know
    refusal_resp = run_ask_agent(
        db=db_session,
        user_id=user_b.id,
        question="What is our parental leave policy in Japan?",
        llm_client=mock_llm,
        settings=settings,
    )
    assert refusal_resp.status == "refusal"
    assert refusal_resp.answer == "I do not know."
    assert refusal_resp.citations == []


def test_ask_invokes_mcp_fetch_for_urls_and_respects_limit(
    db_session: Session,
) -> None:
    """Questions with URLs should invoke mcp-server-fetch up to max_tool_calls."""
    settings = Settings(
        secret_key="step6-secret",
        mcp_fetch_enabled=True,
        mcp_max_tool_calls=1,
    )
    reg = register(
        payload=RegisterRequest(
            name="MCP User", email="mcp@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=settings,
    )
    user = get_current_user(
        token=reg.access_token, db=db_session, settings=settings
    )

    mock_llm = MagicMock()
    mock_llm.embed.side_effect = LLMClientError("skip dense")
    mock_llm.chat.return_value = ChatResult(
        text="Example Domain is reserved for documentation examples.",
        provider="gemini",
        model="gemini-3.5-flash-lite",
        tokens=95,
        latency_ms=210,
    )

    mock_mcp_result = McpToolResult(
        server_name="mcp-server-fetch",
        tool_name="fetch",
        content="Example Domain. This domain is for use in illustrative examples.",
        latency_ms=145,
        status="ok",
    )

    with patch(
        "app.ask_agent.fetch_url_via_mcp",
        return_value=mock_mcp_result,
    ) as mock_fetch:
        resp = run_ask_agent(
            db=db_session,
            user_id=user.id,
            question="Summarize https://example.com and https://another.example.com",
            llm_client=mock_llm,
            settings=settings,
        )

    assert mock_fetch.call_count == 1
    assert resp.status == "grounded"
    assert len(resp.retrieval_meta.mcp_calls) == 1
    assert resp.retrieval_meta.mcp_calls[0].server_name == "mcp-server-fetch"
    assert resp.retrieval_meta.mcp_calls[0].tool_name == "fetch"

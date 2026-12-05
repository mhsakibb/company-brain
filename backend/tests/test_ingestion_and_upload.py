"""Unit tests for Step 3: Docling parsing, chunking, and SHA-256 deduplication."""

from __future__ import annotations

import io
from unittest.mock import patch

import httpx
import pytest
from fastapi import HTTPException, Response, UploadFile
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.auth import get_current_user
from app.chunking import chunk_extracted_document
from app.config import Settings
from app.docling_client import (
    DoclingClient,
    ExtractedBlock,
    ExtractedDocument,
    parse_docling_response,
)
from app.ingestion import ingest_bytes
from app.models import Base, Document
from app.routes_auth import register
from app.routes_documents import list_document_chunks, upload_documents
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


@pytest.fixture()
def test_settings() -> Settings:
    """Provide deterministic test settings."""
    return Settings(secret_key="step3-test-secret")


def test_parse_docling_json_preserves_pages_headings_and_tables() -> None:
    """Docling JSON payload should preserve page_no, headers, and table grids."""
    sample_payload = {
        "document": {
            "md_content": "# Travel Policy",
            "json_content": {
                "pages": {"1": {}, "4": {}},
                "texts": [
                    {
                        "label": "section_header",
                        "text": "International Limits",
                        "prov": [{"page_no": 4}],
                    },
                    {
                        "label": "text",
                        "text": "Limit is USD 1,200 per trip.",
                        "prov": [{"page_no": 4}],
                    },
                ],
                "tables": [
                    {
                        "prov": [{"page_no": 4}],
                        "data": {
                            "grid": [
                                [{"text": "Region"}, {"text": "Meals/Day"}],
                                [{"text": "Europe"}, {"text": "USD 95"}],
                            ]
                        },
                    }
                ],
            },
        }
    }

    extracted = parse_docling_response(sample_payload, "travel.pdf")
    assert extracted.pages == 4
    assert len(extracted.blocks) == 2
    assert extracted.blocks[0].page == 4
    assert extracted.blocks[0].heading == "International Limits"
    assert extracted.blocks[1].table_data is not None
    assert "| Region | Meals/Day |" in extracted.blocks[1].text


def test_chunk_extracted_document_keeps_tables_whole_and_ids_stable() -> None:
    """Chunking must keep page numbers, intact tables, and deterministic IDs."""
    extracted = ExtractedDocument(
        pages=2,
        blocks=[
            ExtractedBlock(
                page=1,
                heading="Overview",
                text="Northwind Labs reimbursement rules.",
            ),
            ExtractedBlock(
                page=2,
                heading="Limits",
                text="| Region | Cap |\n| --- | --- |\n| EU | USD 95 |",
                table_data={"page": 2, "rows": [["Region", "Cap"], ["EU", "USD 95"]]},
            ),
        ],
    )

    chunks_first = chunk_extracted_document(extracted, checksum="abcd1234efgh5678")
    chunks_second = chunk_extracted_document(extracted, checksum="abcd1234efgh5678")

    assert [c.id for c in chunks_first] == [c.id for c in chunks_second]
    assert chunks_first[0].page == 1
    assert chunks_first[1].page == 2
    assert len(chunks_first[1].tables_json) == 1


def test_idempotent_upload_deduplicates_by_checksum_and_enforces_acl(
    db_session: Session, test_settings: Settings
) -> None:
    """Uploading the same file twice must not create duplicate rows."""
    reg_a = register(
        payload=RegisterRequest(
            name="MH Sakib", email="mhsakib@gmail.com", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=test_settings,
    )
    reg_b = register(
        payload=RegisterRequest(
            name="Other User", email="other@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=test_settings,
    )

    user_a = get_current_user(
        token=reg_a.access_token, db=db_session, settings=test_settings
    )
    user_b = get_current_user(
        token=reg_b.access_token, db=db_session, settings=test_settings
    )

    sample_bytes = b"Travel reimbursement limit is USD 1,200 per trip."

    upload_1 = UploadFile(filename="policy.txt", file=io.BytesIO(sample_bytes))
    res_1 = upload_documents(files=[upload_1], current_user=user_a, db=db_session)
    assert res_1.indexed_count == 1
    assert res_1.duplicate_count == 0
    doc_id = res_1.results[0].document.id

    # Re-upload identical bytes -> duplicate_skipped
    upload_2 = UploadFile(filename="policy_copy.txt", file=io.BytesIO(sample_bytes))
    res_2 = upload_documents(files=[upload_2], current_user=user_a, db=db_session)
    assert res_2.indexed_count == 0
    assert res_2.duplicate_count == 1
    assert res_2.results[0].status == "duplicate_skipped"

    total_docs = db_session.execute(
        select(Document).where(Document.owner_id == user_a.id)
    ).scalars().all()
    assert len(total_docs) == 1

    # User A can inspect chunks; User B is blocked with 403 No access
    chunks_a = list_document_chunks(doc_id, current_user=user_a, db=db_session)
    assert len(chunks_a) == 1
    assert chunks_a[0].page == 1

    with pytest.raises(HTTPException) as denied:
        list_document_chunks(doc_id, current_user=user_b, db=db_session)
    assert denied.value.status_code == 403
    assert denied.value.detail == "No access"


def test_ingest_bytes_calls_docling_for_pdf(
    db_session: Session, test_settings: Settings
) -> None:
    """Binary PDF files should route through DoclingClient and store chunks."""
    reg = register(
        payload=RegisterRequest(
            name="MH Sakib", email="docling@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=test_settings,
    )
    user = get_current_user(
        token=reg.access_token, db=db_session, settings=test_settings
    )

    mock_extracted = ExtractedDocument(
        pages=4,
        blocks=[
            ExtractedBlock(
                page=4,
                heading="Travel Limits",
                text="Limit is USD 1,200 per trip.",
            )
        ],
    )

    with patch(
        "app.docling_client.DoclingClient.convert_bytes",
        return_value=mock_extracted,
    ):
        outcome = ingest_bytes(
            db=db_session,
            owner=user,
            filename="travel.pdf",
            file_bytes=b"%PDF-1.4 fake bytes",
            source_type="fixture",
        )

    assert outcome.status == "indexed"
    assert outcome.document.pages == 4
    assert outcome.chunk_count == 1


def test_docling_client_multipart_upload_with_mock_transport() -> None:
    """DoclingClient.convert_bytes must serialize multipart form data cleanly."""

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/convert/file"
        assert b"to_formats" in request.content
        return httpx.Response(
            200,
            json={
                "document": {
                    "md_content": "# Policy",
                    "json_content": {
                        "pages": {"1": {}},
                        "texts": [
                            {
                                "label": "text",
                                "text": "Multipart ok.",
                                "prov": [{"page_no": 1}],
                            }
                        ],
                        "tables": [],
                    },
                }
            },
        )

    client = DoclingClient(
        settings=Settings(docling_url="http://docling:5001"),
        transport=httpx.MockTransport(handler),
    )
    extracted = client.convert_bytes("sample.pdf", b"%PDF-1.4", "application/pdf")
    assert extracted.pages == 1
    assert extracted.blocks[0].text == "Multipart ok."

"""Idempotent document ingestion service keyed on SHA-256 checksum."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.chunking import chunk_extracted_document
from app.docling_client import DoclingClient
from app.models import Chunk, Document, User

SUPPORTED_MIME_BY_EXT: dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
    "html": "text/html",
    "htm": "text/html",
    "md": "text/markdown",
    "txt": "text/plain",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
}


class UnsupportedFileError(ValueError):
    """Raised when an uploaded file extension is not supported."""


@dataclass(frozen=True)
class IngestionOutcome:
    """Result of ingesting a single file for a user."""

    status: str  # "indexed" | "duplicate_skipped"
    document: Document
    chunk_count: int


def compute_sha256(file_bytes: bytes) -> str:
    """Compute SHA-256 hex digest of raw file bytes."""
    return hashlib.sha256(file_bytes).hexdigest()


def detect_mime_type(filename: str, provided_mime: str | None = None) -> str:
    """Validate file extension and return canonical MIME type."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED_MIME_BY_EXT:
        raise UnsupportedFileError(
            f"Unsupported file format for '{filename}'. "
            "Supported: PDF, DOCX, PPTX, XLSX, CSV, HTML, MD, TXT, PNG, JPG, WEBP."
        )
    if provided_mime and provided_mime != "application/octet-stream":
        return provided_mime
    return SUPPORTED_MIME_BY_EXT[ext]


def ingest_bytes(
    *,
    db: Session,
    owner: User,
    filename: str,
    file_bytes: bytes,
    source_type: str = "upload",
    source_path: str | None = None,
    drive_file_id: str | None = None,
    revision: str = "rev-1",
    provided_mime: str | None = None,
    docling_client: DoclingClient | None = None,
) -> IngestionOutcome:
    """Extract, chunk, and store a document idempotently using SHA-256 checksum."""
    mime = detect_mime_type(filename, provided_mime)
    checksum = compute_sha256(file_bytes)

    existing = db.execute(
        select(Document).where(
            Document.owner_id == owner.id,
            Document.checksum == checksum,
        )
    ).scalar_one_or_none()

    if existing and existing.status == "ready":
        existing_chunks = len(existing.chunks)
        return IngestionOutcome(
            status="duplicate_skipped",
            document=existing,
            chunk_count=existing_chunks,
        )

    client = docling_client or DoclingClient()
    extracted = client.convert_bytes(
        filename=filename, file_bytes=file_bytes, mime=mime
    )
    chunk_drafts = chunk_extracted_document(extracted, checksum=checksum)

    title = Path(filename).stem.replace("_", " ").strip() or filename
    doc_path = source_path or f"/{source_type}/{filename}"
    source_id = f"src-{source_type}-{checksum[:10]}"

    doc = existing or Document(
        source_id=source_id,
        drive_file_id=drive_file_id,
        revision=revision,
        title=title,
        path=doc_path,
        mime=mime,
        source_type=source_type,
        owner_id=owner.id,
        acl=[owner.id],
        pages=extracted.pages,
        checksum=checksum,
        status="ready",
    )

    if existing:
        existing.chunks.clear()
        existing.pages = extracted.pages
        existing.revision = revision
        existing.status = "ready"
    else:
        db.add(doc)
        db.flush()

    for draft in chunk_drafts:
        db.add(
            Chunk(
                id=f"{doc.id[:8]}-{draft.id}",
                document_id=doc.id,
                owner_id=owner.id,
                page=draft.page,
                heading=draft.heading,
                text=draft.text,
                tables_json=draft.tables_json,
            )
        )

    db.commit()
    db.refresh(doc)

    return IngestionOutcome(
        status="indexed",
        document=doc,
        chunk_count=len(chunk_drafts),
    )

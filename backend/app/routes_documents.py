"""ACL-scoped Document Registry, Upload, and Ingestion endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import Settings, get_settings
from app.db import get_db
from app.docling_client import DoclingError
from app.ingestion import UnsupportedFileError, ingest_bytes
from app.models import Chunk, Document, User
from app.schemas import (
    ChunkPublic,
    DocumentPublic,
    DocumentsListResponse,
    IngestRequest,
    UploadedFileResult,
    UploadResponse,
)

router = APIRouter(tags=["documents"])


def user_can_access_document(doc: Document, user_id: str) -> bool:
    """Return True if user owns the document or is listed in its ACL."""
    return doc.owner_id == user_id or user_id in (doc.acl or [])


def _to_public_document(doc: Document) -> DocumentPublic:
    return DocumentPublic(
        id=doc.id,
        source_id=doc.source_id,
        drive_file_id=doc.drive_file_id,
        revision=doc.revision,
        title=doc.title,
        path=doc.path,
        mime=doc.mime,
        source_type=doc.source_type,
        owner_id=doc.owner_id,
        acl=list(doc.acl or []),
        pages=doc.pages,
        checksum=doc.checksum,
        status=doc.status,
        updated_at=doc.updated_at,
    )


@router.get("/documents", response_model=DocumentsListResponse)
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentsListResponse:
    """List only documents accessible to the authenticated user."""
    all_docs = (
        db.execute(select(Document).order_by(Document.updated_at.desc()))
        .scalars()
        .all()
    )
    accessible = [
        _to_public_document(doc)
        for doc in all_docs
        if user_can_access_document(doc, current_user.id)
    ]
    return DocumentsListResponse(documents=accessible, total=len(accessible))


@router.get("/documents/{document_id}", response_model=DocumentPublic)
def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentPublic:
    """Fetch a single document only if the user has ACL permission."""
    doc = db.execute(
        select(Document).where(Document.id == document_id)
    ).scalar_one_or_none()

    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    if not user_can_access_document(doc, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access",
        )

    return _to_public_document(doc)


@router.get("/documents/{document_id}/chunks", response_model=list[ChunkPublic])
def list_document_chunks(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChunkPublic]:
    """Return page-numbered extracted chunks for an authorized document."""
    doc = db.execute(
        select(Document).where(Document.id == document_id)
    ).scalar_one_or_none()

    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    if not user_can_access_document(doc, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access",
        )

    chunks = (
        db.execute(
            select(Chunk)
            .where(Chunk.document_id == doc.id)
            .order_by(Chunk.page.asc(), Chunk.id.asc())
        )
        .scalars()
        .all()
    )

    return [
        ChunkPublic(
            id=chunk.id,
            document_id=chunk.document_id,
            page=chunk.page,
            heading=chunk.heading,
            text=chunk.text,
            tables_json=list(chunk.tables_json or []),
        )
        for chunk in chunks
    ]


@router.post("/upload", response_model=UploadResponse)
def upload_documents(
    files: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UploadResponse:
    """Upload one or more files, extract via Docling, and deduplicate by SHA-256."""
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide at least one file.",
        )

    results: list[UploadedFileResult] = []
    indexed_count = 0
    duplicate_count = 0

    for upload_file in files:
        filename = upload_file.filename or "untitled"
        file_bytes = upload_file.file.read()
        if not file_bytes:
            results.append(
                UploadedFileResult(
                    filename=filename,
                    status="error",
                    error="Uploaded file is empty.",
                )
            )
            continue

        try:
            outcome = ingest_bytes(
                db=db,
                owner=current_user,
                filename=filename,
                file_bytes=file_bytes,
                source_type="upload",
                provided_mime=upload_file.content_type,
            )
            if outcome.status == "indexed":
                indexed_count += 1
            elif outcome.status == "duplicate_skipped":
                duplicate_count += 1

            results.append(
                UploadedFileResult(
                    filename=filename,
                    status=outcome.status,
                    chunk_count=outcome.chunk_count,
                    document=_to_public_document(outcome.document),
                )
            )
        except (UnsupportedFileError, DoclingError) as exc:
            results.append(
                UploadedFileResult(
                    filename=filename,
                    status="error",
                    error=str(exc),
                )
            )

    return UploadResponse(
        results=results,
        indexed_count=indexed_count,
        duplicate_count=duplicate_count,
    )


@router.post("/ingest", response_model=UploadResponse)
def ingest_from_corpus(
    payload: IngestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> UploadResponse:
    """Ingest a file (or 'all') from CORPUS_DIR using the same Docling pipeline."""
    corpus_root = Path(settings.corpus_dir).resolve()
    if not corpus_root.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Corpus directory not found: {corpus_root}",
        )

    if payload.filename.strip().lower() == "all":
        targets = sorted(p for p in corpus_root.iterdir() if p.is_file())
    else:
        candidate = (corpus_root / payload.filename).resolve()
        if not str(candidate).startswith(str(corpus_root)) or not candidate.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Corpus file not found: {payload.filename}",
            )
        targets = [candidate]

    results: list[UploadedFileResult] = []
    indexed_count = 0
    duplicate_count = 0

    for target_path in targets:
        try:
            outcome = ingest_bytes(
                db=db,
                owner=current_user,
                filename=target_path.name,
                file_bytes=target_path.read_bytes(),
                source_type="fixture",
                source_path=f"/corpus/{target_path.name}",
            )
            if outcome.status == "indexed":
                indexed_count += 1
            elif outcome.status == "duplicate_skipped":
                duplicate_count += 1

            results.append(
                UploadedFileResult(
                    filename=target_path.name,
                    status=outcome.status,
                    chunk_count=outcome.chunk_count,
                    document=_to_public_document(outcome.document),
                )
            )
        except (UnsupportedFileError, DoclingError) as exc:
            results.append(
                UploadedFileResult(
                    filename=target_path.name,
                    status="error",
                    error=str(exc),
                )
            )

    return UploadResponse(
        results=results,
        indexed_count=indexed_count,
        duplicate_count=duplicate_count,
    )

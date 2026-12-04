"""ACL-scoped Document Registry endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import Document, User
from app.schemas import DocumentPublic, DocumentsListResponse

router = APIRouter(prefix="/documents", tags=["documents"])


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


@router.get("", response_model=DocumentsListResponse)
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


@router.get("/{document_id}", response_model=DocumentPublic)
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

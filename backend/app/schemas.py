"""Pydantic request and response schemas for Step 2 auth and document registry."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    """Payload for email + password user registration."""

    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    """Payload for email + password sign-in."""

    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserPublic(BaseModel):
    """Public user representation (never exposes password_hash)."""

    id: str
    email: str
    name: str
    auth_provider: str
    role: str
    created_at: datetime


class AuthResponse(BaseModel):
    """Returned after successful sign-up or login."""

    user: UserPublic
    access_token: str
    token_type: str = "bearer"


class DocumentPublic(BaseModel):
    """Public document metadata entry for /documents."""

    id: str
    source_id: str
    drive_file_id: str | None
    revision: str
    title: str
    path: str
    mime: str
    source_type: str
    owner_id: str
    acl: list[str]
    pages: int
    checksum: str
    status: str
    updated_at: datetime


class DocumentsListResponse(BaseModel):
    """Response envelope for GET /documents."""

    documents: list[DocumentPublic]
    total: int


class ChunkPublic(BaseModel):
    """Public chunk payload returned when inspecting a document's pages."""

    id: str
    document_id: str
    page: int
    heading: str
    text: str
    tables_json: list[dict]


class UploadedFileResult(BaseModel):
    """Per-file outcome returned by POST /upload and POST /ingest."""

    filename: str
    status: str  # "indexed" | "duplicate_skipped" | "error"
    chunk_count: int = 0
    document: DocumentPublic | None = None
    error: str | None = None


class UploadResponse(BaseModel):
    """Response returned after uploading one or more documents."""

    results: list[UploadedFileResult]
    indexed_count: int
    duplicate_count: int


class IngestRequest(BaseModel):
    """Request body for POST /ingest from local corpus_dir."""

    filename: str = Field(
        default="01_travel_and_expense_policy.pdf",
        description="Relative file in CORPUS_DIR, or 'all' to ingest all files.",
    )

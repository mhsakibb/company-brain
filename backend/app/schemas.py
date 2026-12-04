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

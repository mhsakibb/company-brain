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


class SyncRequest(BaseModel):
    """Request body for POST /sync (fixture or Google Drive)."""

    source: str = Field(
        default="fixture",
        description="Source adapter to sync: 'fixture' or 'drive'.",
    )
    folder_id: str | None = Field(
        default=None,
        description="Optional Google Drive folder ID (defaults to env setting).",
    )
    limit: int | None = Field(
        default=None,
        ge=1,
        le=100,
        description="Optional max number of changed files to process in this run.",
    )


class SyncResponse(BaseModel):
    """Summary returned by POST /sync."""

    source: str
    folder_id: str
    incremental: bool
    examined_files: int
    indexed_count: int
    duplicate_count: int
    error_count: int
    next_page_token: str | None
    results: list[UploadedFileResult]


class SyncStatePublic(BaseModel):
    """Public summary of one source sync cursor."""

    source_type: str
    folder_id: str
    page_token: str | None
    tracked_files: int
    last_synced_at: datetime


class SyncStatusResponse(BaseModel):
    """Sync readiness and Drive connection status for current user."""

    drive_connected: bool
    default_drive_folder_id: str
    states: list[SyncStatePublic]


class SearchResultItem(BaseModel):
    """Single hybrid retrieval result returned by GET /search."""

    doc: str
    doc_id: str
    chunk_id: str
    page: int
    heading: str
    snippet: str
    score: float
    source_type: str
    mime: str
    matched_by: list[str]


class SearchResponse(BaseModel):
    """Response envelope for GET /search."""

    query: str
    total: int
    retrieval_mode: str
    results: list[SearchResultItem]


class ReindexResponse(BaseModel):
    """Summary returned by POST /search/reindex."""

    documents_processed: int
    chunks_indexed: int
    cache_hits: int
    api_embedded: int


class AskRequest(BaseModel):
    """Request body for POST /ask."""

    question: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=5, ge=1, le=10)


class CitationItem(BaseModel):
    """Verified source citation returned by POST /ask."""

    index: int
    doc_id: str
    doc_title: str
    page: int
    chunk_id: str
    snippet: str
    source_type: str


class McpCallRecord(BaseModel):
    """Telemetry record for an MCP tool invocation."""

    server_name: str
    tool_name: str
    latency_ms: int
    status: str


class AskRetrievalMeta(BaseModel):
    """Explanation metadata for how an answer was produced."""

    retrieval: str
    fusion: str
    chunks_used: str
    permission: str
    latency_ms: int
    tokens: int
    model: str
    provider: str
    sources_used: list[str]
    mcp_calls: list[McpCallRecord] = Field(default_factory=list)


class AskResponse(BaseModel):
    """Grounded Q&A response returned by POST /ask."""

    trace_id: str
    answer: str
    status: str  # "grounded" | "refusal" | "no_access"
    citations: list[CitationItem]
    retrieval_meta: AskRetrievalMeta


class OpsQuestionLog(BaseModel):
    """Single recent question telemetry row for Operations UI."""

    id: str
    time: str
    question: str
    top_document: str
    citations_count: int
    latency_sec: float
    tokens: int
    provider: str
    error_code: int | None = None


class OpsMetricsResponse(BaseModel):
    """Aggregated retrieval quality, latency, and recent questions."""

    hit_at_5_pct: int
    citation_accuracy_pct: int
    refusals_correct: int
    refusals_total: int
    p50_latency_sec: float
    total_sampled: int
    errors_429_count: int
    recent_questions: list[OpsQuestionLog]

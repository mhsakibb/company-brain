"""Incremental synchronization service for fixture and Google Drive connectors."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import refresh_google_access_token
from app.config import Settings
from app.connectors import (
    ConnectorError,
    GoogleDriveConnector,
    LocalFixtureConnector,
    SourceConnector,
)
from app.docling_client import DoclingClient, DoclingError
from app.ingestion import UnsupportedFileError, ingest_bytes
from app.models import DriveCredential, SyncState, User
from app.routes_documents import _to_public_document
from app.schemas import SyncResponse, UploadedFileResult


def _build_connector(
    *,
    db: Session,
    user: User,
    settings: Settings,
    source_type: str,
    target_folder: str,
) -> tuple[SourceConnector, DriveCredential | None]:
    if source_type == "fixture":
        return LocalFixtureConnector(settings.corpus_dir), None

    if source_type != "drive":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid sync source. Expected 'fixture' or 'drive'.",
        )

    if not target_folder:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Google Drive folder ID is missing. Set GOOGLE_DRIVE_FOLDER_ID "
                "in .env or pass folder_id in the request."
            ),
        )

    cred = db.execute(
        select(DriveCredential).where(DriveCredential.user_id == user.id)
    ).scalar_one_or_none()

    if not cred:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Google Drive is not connected for this user. Sign in via "
                "GET /auth/google/login first to authorize drive.readonly."
            ),
        )

    return GoogleDriveConnector(cred.access_token, target_folder), cred


def run_sync(
    *,
    db: Session,
    user: User,
    settings: Settings,
    source: str = "fixture",
    folder_id: str | None = None,
    limit: int | None = None,
    connector_override: SourceConnector | None = None,
    docling_client: DoclingClient | None = None,
) -> SyncResponse:
    """Synchronize new/changed files from fixture folder or Google Drive."""
    source_type = source.strip().lower()
    target_folder = (
        "local-corpus"
        if source_type == "fixture"
        else (folder_id or settings.google_drive_folder_id).strip()
    )

    sync_state = db.execute(
        select(SyncState).where(
            SyncState.user_id == user.id,
            SyncState.source_type == source_type,
            SyncState.folder_id == target_folder,
        )
    ).scalar_one_or_none()

    if not sync_state:
        sync_state = SyncState(
            user_id=user.id,
            source_type=source_type,
            folder_id=target_folder,
            page_token=None,
            file_revisions={},
        )
        db.add(sync_state)
        db.flush()

    drive_cred: DriveCredential | None = None
    if connector_override is not None:
        connector = connector_override
    else:
        connector, drive_cred = _build_connector(
            db=db,
            user=user,
            settings=settings,
            source_type=source_type,
            target_folder=target_folder,
        )

    known_revisions = dict(sync_state.file_revisions or {})

    try:
        batch = connector.list_changes(
            since_token=sync_state.page_token,
            known_revisions=known_revisions,
        )
    except ConnectorError as exc:
        # Attempt one OAuth access-token refresh if Drive returned an auth error
        if (
            drive_cred is not None
            and drive_cred.refresh_token
            and "401" in str(exc)
        ):
            new_token = refresh_google_access_token(
                drive_cred.refresh_token, settings
            )
            if new_token:
                drive_cred.access_token = new_token
                db.commit()
                refreshed = GoogleDriveConnector(new_token, target_folder)
                batch = refreshed.list_changes(
                    since_token=sync_state.page_token,
                    known_revisions=known_revisions,
                )
                connector = refreshed
            else:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
                ) from exc
        else:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
            ) from exc

    items = batch.items[:limit] if limit is not None else batch.items
    results: list[UploadedFileResult] = []
    indexed_count = 0
    duplicate_count = 0
    error_count = 0

    for item in items:
        try:
            raw_bytes = connector.fetch_file_bytes(item)
            outcome = ingest_bytes(
                db=db,
                owner=user,
                filename=item.name,
                file_bytes=raw_bytes,
                source_type=source_type,
                source_path=item.path,
                drive_file_id=(
                    item.external_id if source_type == "drive" else None
                ),
                revision=item.revision,
                provided_mime=item.mime,
                docling_client=docling_client,
            )

            known_revisions[item.external_id] = item.revision
            if outcome.status == "indexed":
                indexed_count += 1
            elif outcome.status == "duplicate_skipped":
                duplicate_count += 1

            results.append(
                UploadedFileResult(
                    filename=item.name,
                    status=outcome.status,
                    chunk_count=outcome.chunk_count,
                    document=_to_public_document(outcome.document),
                )
            )
        except (ConnectorError, UnsupportedFileError, DoclingError) as exc:
            error_count += 1
            results.append(
                UploadedFileResult(
                    filename=item.name,
                    status="error",
                    error=str(exc),
                )
            )

    if limit is None or len(items) == len(batch.items):
        sync_state.page_token = batch.next_page_token
    sync_state.file_revisions = dict(known_revisions)
    db.commit()

    return SyncResponse(
        source=source_type,
        folder_id=target_folder,
        incremental=batch.incremental,
        examined_files=len(items),
        indexed_count=indexed_count,
        duplicate_count=duplicate_count,
        error_count=error_count,
        next_page_token=sync_state.page_token,
        results=results,
    )

"""Synchronization API routes for local fixture and Google Drive folders."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import Settings, get_settings
from app.db import get_db
from app.models import DriveCredential, SyncState, User
from app.schemas import (
    SyncRequest,
    SyncResponse,
    SyncStatePublic,
    SyncStatusResponse,
)
from app.sync_service import run_sync

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("", response_model=SyncResponse)
def sync_documents(
    payload: SyncRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SyncResponse:
    """Synchronize changed files from 'fixture' corpus or Google 'drive'."""
    return run_sync(
        db=db,
        user=current_user,
        settings=settings,
        source=payload.source,
        folder_id=payload.folder_id,
        limit=payload.limit,
    )


@router.get("/status", response_model=SyncStatusResponse)
def sync_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SyncStatusResponse:
    """Report Drive connection status and incremental sync cursors."""
    cred = db.execute(
        select(DriveCredential).where(DriveCredential.user_id == current_user.id)
    ).scalar_one_or_none()

    states = (
        db.execute(
            select(SyncState)
            .where(SyncState.user_id == current_user.id)
            .order_by(SyncState.last_synced_at.desc())
        )
        .scalars()
        .all()
    )

    return SyncStatusResponse(
        drive_connected=cred is not None,
        default_drive_folder_id=settings.google_drive_folder_id,
        states=[
            SyncStatePublic(
                source_type=s.source_type,
                folder_id=s.folder_id,
                page_token=s.page_token,
                tracked_files=len(s.file_revisions or {}),
                last_synced_at=s.last_synced_at,
            )
            for s in states
        ],
    )

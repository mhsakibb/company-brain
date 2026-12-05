"""Unit tests for Step 4: LocalFixtureConnector, GoogleDriveConnector, and /sync."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from fastapi import Response
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.auth import get_current_user
from app.config import Settings
from app.connectors import GoogleDriveConnector, LocalFixtureConnector
from app.docling_client import DoclingClient
from app.models import Base, DriveCredential
from app.routes_auth import register
from app.routes_sync import sync_status
from app.schemas import RegisterRequest
from app.sync_service import run_sync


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


def test_local_fixture_connector_incremental_sync(tmp_path: Path) -> None:
    """Fixture adapter must skip unchanged files and re-read only modified ones."""
    (tmp_path / "policy.txt").write_text("Travel cap is USD 1,200.", encoding="utf-8")
    (tmp_path / "notes.md").write_text("# Team Notes", encoding="utf-8")

    connector = LocalFixtureConnector(tmp_path)

    first = connector.list_changes(since_token=None, known_revisions={})
    assert first.incremental is False
    assert len(first.items) == 2

    revisions = {item.external_id: item.revision for item in first.items}
    second = connector.list_changes(
        since_token=first.next_page_token, known_revisions=revisions
    )
    assert second.incremental is True
    assert len(second.items) == 0

    # Modify one file -> only that one file should appear in 3rd sync
    (tmp_path / "notes.md").write_text("# Updated Team Notes v2", encoding="utf-8")
    third = connector.list_changes(
        since_token=second.next_page_token, known_revisions=revisions
    )
    assert third.incremental is True
    assert [item.external_id for item in third.items] == ["notes.md"]


def test_google_drive_connector_export_and_changes_api() -> None:
    """GoogleDriveConnector must list, export Google Docs/Sheets, and use Changes."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/drive/v3/changes/startPageToken":
            return httpx.Response(200, json={"startPageToken": "tok-100"})

        if path == "/drive/v3/files":
            return httpx.Response(
                200,
                json={
                    "files": [
                        {
                            "id": "gdoc-1",
                            "name": "Project Notes",
                            "mimeType": "application/vnd.google-apps.document",
                            "modifiedTime": "2025-05-01T10:00:00Z",
                        },
                        {
                            "id": "gsheet-1",
                            "name": "Q3 Budget",
                            "mimeType": "application/vnd.google-apps.spreadsheet",
                            "modifiedTime": "2025-05-01T11:00:00Z",
                        },
                    ]
                },
            )

        if path == "/drive/v3/files/gdoc-1/export":
            assert request.url.params["mimeType"] == "application/pdf"
            return httpx.Response(200, content=b"%PDF-exported-doc")

        if path == "/drive/v3/files/gsheet-1/export":
            assert request.url.params["mimeType"] == "text/csv"
            return httpx.Response(200, content=b"team,budget\nplatform,24000\n")

        if path == "/drive/v3/changes":
            assert request.url.params["pageToken"] == "tok-100"
            return httpx.Response(
                200,
                json={
                    "newStartPageToken": "tok-101",
                    "changes": [
                        {
                            "fileId": "gdoc-1",
                            "removed": False,
                            "file": {
                                "id": "gdoc-1",
                                "name": "Project Notes",
                                "mimeType": "application/vnd.google-apps.document",
                                "parents": ["folder-abc"],
                                "modifiedTime": "2025-05-01T10:00:00Z",
                            },
                        },
                        {
                            "fileId": "gsheet-1",
                            "removed": False,
                            "file": {
                                "id": "gsheet-1",
                                "name": "Q3 Budget",
                                "mimeType": "application/vnd.google-apps.spreadsheet",
                                "parents": ["folder-abc"],
                                "modifiedTime": "2025-05-02T09:00:00Z",
                            },
                        },
                    ],
                },
            )

        raise AssertionError(f"Unexpected path: {path}")

    connector = GoogleDriveConnector(
        access_token="fake-token",
        folder_id="folder-abc",
        transport=httpx.MockTransport(handler),
    )

    first = connector.list_changes(since_token=None, known_revisions={})
    assert first.incremental is False
    assert first.next_page_token == "tok-100"
    assert [item.name for item in first.items] == [
        "Project Notes.pdf",
        "Q3 Budget.csv",
    ]
    assert connector.fetch_file_bytes(first.items[0]) == b"%PDF-exported-doc"
    assert b"platform,24000" in connector.fetch_file_bytes(first.items[1])

    revisions = {item.external_id: item.revision for item in first.items}
    second = connector.list_changes(
        since_token=first.next_page_token, known_revisions=revisions
    )
    assert second.incremental is True
    assert second.next_page_token == "tok-101"
    # Only gsheet-1 had a changed modifiedTime!
    assert [item.external_id for item in second.items] == ["gsheet-1"]


def test_run_sync_fixture_and_drive_status(
    db_session: Session, tmp_path: Path
) -> None:
    """run_sync should index new fixture files once and skip unchanged runs."""
    (tmp_path / "handbook.txt").write_text(
        "Wellness allowance is USD 500 per year.", encoding="utf-8"
    )
    settings = Settings(secret_key="step4-secret", corpus_dir=str(tmp_path))

    reg = register(
        payload=RegisterRequest(
            name="MH Sakib", email="sync@northwind.example", password="password123"
        ),
        response=Response(),
        db=db_session,
        settings=settings,
    )
    user = get_current_user(
        token=reg.access_token, db=db_session, settings=settings
    )

    first_sync = run_sync(
        db=db_session,
        user=user,
        settings=settings,
        source="fixture",
        docling_client=DoclingClient(settings=settings),
    )
    assert first_sync.incremental is False
    assert first_sync.examined_files == 1
    assert first_sync.indexed_count == 1

    second_sync = run_sync(
        db=db_session,
        user=user,
        settings=settings,
        source="fixture",
        docling_client=DoclingClient(settings=settings),
    )
    assert second_sync.incremental is True
    assert second_sync.examined_files == 0

    # Verify sync_status reflects tracked fixture state & Drive connection
    db_session.add(
        DriveCredential(user_id=user.id, access_token="mock-drive-token")
    )
    db_session.commit()

    status_resp = sync_status(
        current_user=user, db=db_session, settings=settings
    )
    assert status_resp.drive_connected is True
    assert status_resp.states[0].source_type == "fixture"
    assert status_resp.states[0].tracked_files == 1

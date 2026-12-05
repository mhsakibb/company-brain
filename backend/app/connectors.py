"""Unified SourceConnector interface with LocalFixture and GoogleDrive adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from app.ingestion import SUPPORTED_MIME_BY_EXT

DRIVE_FILES_URL = "https://www.googleapis.com/drive/v3/files"
DRIVE_CHANGES_URL = "https://www.googleapis.com/drive/v3/changes"
DRIVE_START_PAGE_TOKEN_URL = (
    "https://www.googleapis.com/drive/v3/changes/startPageToken"
)

GOOGLE_EXPORT_MAP: dict[str, tuple[str, str]] = {
    "application/vnd.google-apps.document": ("application/pdf", ".pdf"),
    "application/vnd.google-apps.spreadsheet": ("text/csv", ".csv"),
    "application/vnd.google-apps.presentation": ("application/pdf", ".pdf"),
}


class ConnectorError(RuntimeError):
    """Raised when a source connector fails to list or fetch files."""


@dataclass(frozen=True)
class RemoteFileItem:
    """Normalized file descriptor emitted by any SourceConnector."""

    external_id: str
    name: str
    path: str
    mime: str
    revision: str
    is_google_native: bool = False
    export_mime: str | None = None
    removed: bool = False


@dataclass(frozen=True)
class SyncBatch:
    """Delta batch returned by SourceConnector.list_changes()."""

    items: list[RemoteFileItem]
    next_page_token: str | None
    incremental: bool


class SourceConnector(ABC):
    """Common interface for LocalFixtureConnector and GoogleDriveConnector."""

    @abstractmethod
    def list_changes(
        self,
        since_token: str | None,
        known_revisions: dict[str, str],
    ) -> SyncBatch:
        """Return changed or new files since the previous sync cursor."""

    @abstractmethod
    def fetch_file_bytes(self, item: RemoteFileItem) -> bytes:
        """Download or read raw bytes (exporting Google Workspace files if needed)."""


class LocalFixtureConnector(SourceConnector):
    """Local folder adapter mirroring GoogleDriveConnector for OAuth-free runs."""

    def __init__(self, corpus_dir: str | Path) -> None:
        self.corpus_dir = Path(corpus_dir).resolve()

    def list_changes(
        self,
        since_token: str | None,
        known_revisions: dict[str, str],
    ) -> SyncBatch:
        if not self.corpus_dir.exists():
            raise ConnectorError(f"Corpus folder not found: {self.corpus_dir}")

        incremental = since_token is not None
        changed_items: list[RemoteFileItem] = []

        for file_path in sorted(p for p in self.corpus_dir.iterdir() if p.is_file()):
            ext = file_path.suffix.lstrip(".").lower()
            if ext not in SUPPORTED_MIME_BY_EXT:
                continue

            stat = file_path.stat()
            revision = f"{stat.st_mtime_ns}:{stat.st_size}"
            external_id = file_path.name

            if incremental and known_revisions.get(external_id) == revision:
                continue

            changed_items.append(
                RemoteFileItem(
                    external_id=external_id,
                    name=file_path.name,
                    path=f"/fixture/{file_path.name}",
                    mime=SUPPORTED_MIME_BY_EXT[ext],
                    revision=revision,
                )
            )

        next_token = f"fixture-v1-{len(known_revisions) + len(changed_items)}"
        return SyncBatch(
            items=changed_items,
            next_page_token=next_token,
            incremental=incremental,
        )

    def fetch_file_bytes(self, item: RemoteFileItem) -> bytes:
        target = (self.corpus_dir / item.external_id).resolve()
        if not str(target).startswith(str(self.corpus_dir)) or not target.is_file():
            raise ConnectorError(f"Fixture file not found: {item.external_id}")
        return target.read_bytes()


class GoogleDriveConnector(SourceConnector):
    """Google Drive API v3 adapter supporting export and Changes API sync."""

    def __init__(
        self,
        access_token: str,
        folder_id: str,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.access_token = access_token
        self.folder_id = folder_id.strip()
        self.transport = transport

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}"}

    def _normalize_drive_file(self, raw: dict[str, Any]) -> RemoteFileItem | None:
        file_id = str(raw.get("id") or "").strip()
        name = str(raw.get("name") or "").strip()
        mime = str(raw.get("mimeType") or "").strip()
        revision = str(
            raw.get("modifiedTime")
            or raw.get("md5Checksum")
            or raw.get("version")
            or "1"
        )
        if not file_id or not name or mime == "application/vnd.google-apps.folder":
            return None

        if mime in GOOGLE_EXPORT_MAP:
            export_mime, suffix = GOOGLE_EXPORT_MAP[mime]
            export_name = name if name.lower().endswith(suffix) else f"{name}{suffix}"
            return RemoteFileItem(
                external_id=file_id,
                name=export_name,
                path=f"/drive/{self.folder_id}/{export_name}",
                mime=export_mime,
                revision=revision,
                is_google_native=True,
                export_mime=export_mime,
            )

        return RemoteFileItem(
            external_id=file_id,
            name=name,
            path=f"/drive/{self.folder_id}/{name}",
            mime=mime or "application/octet-stream",
            revision=revision,
        )

    def list_changes(
        self,
        since_token: str | None,
        known_revisions: dict[str, str],
    ) -> SyncBatch:
        if not self.folder_id:
            raise ConnectorError(
                "GOOGLE_DRIVE_FOLDER_ID is missing. Set it in .env or request body."
            )

        try:
            with httpx.Client(timeout=30.0, transport=self.transport) as client:
                if since_token is None:
                    return self._initial_folder_list(client)
                return self._incremental_changes(client, since_token, known_revisions)
        except httpx.HTTPError as exc:
            raise ConnectorError(f"Google Drive API request failed: {exc}") from exc

    def _initial_folder_list(self, client: httpx.Client) -> SyncBatch:
        token_resp = client.get(
            DRIVE_START_PAGE_TOKEN_URL, headers=self._headers()
        )
        token_resp.raise_for_status()
        start_token = str(token_resp.json().get("startPageToken") or "")

        items: list[RemoteFileItem] = []
        page_token: str | None = None
        query = f"'{self.folder_id}' in parents and trashed = false"

        while True:
            params: dict[str, Any] = {
                "q": query,
                "fields": (
                    "nextPageToken, files(id, name, mimeType, modifiedTime, "
                    "md5Checksum, version)"
                ),
                "pageSize": 100,
            }
            if page_token:
                params["pageToken"] = page_token

            resp = client.get(DRIVE_FILES_URL, headers=self._headers(), params=params)
            resp.raise_for_status()
            payload = resp.json()

            for raw in payload.get("files") or []:
                normalized = self._normalize_drive_file(raw)
                if normalized:
                    items.append(normalized)

            page_token = payload.get("nextPageToken")
            if not page_token:
                break

        return SyncBatch(items=items, next_page_token=start_token, incremental=False)

    def _incremental_changes(
        self,
        client: httpx.Client,
        since_token: str,
        known_revisions: dict[str, str],
    ) -> SyncBatch:
        items: list[RemoteFileItem] = []
        page_token: str | None = since_token
        new_start_token: str | None = since_token

        while page_token:
            resp = client.get(
                DRIVE_CHANGES_URL,
                headers=self._headers(),
                params={
                    "pageToken": page_token,
                    "fields": (
                        "nextPageToken, newStartPageToken, "
                        "changes(fileId, removed, file(id, name, mimeType, "
                        "parents, trashed, modifiedTime, md5Checksum, version))"
                    ),
                },
            )
            resp.raise_for_status()
            payload = resp.json()

            for change in payload.get("changes") or []:
                if change.get("removed"):
                    continue
                file_obj = change.get("file") or {}
                if file_obj.get("trashed"):
                    continue
                parents = file_obj.get("parents") or []
                if parents and self.folder_id not in parents:
                    continue

                normalized = self._normalize_drive_file(file_obj)
                if not normalized:
                    continue
                if known_revisions.get(normalized.external_id) == normalized.revision:
                    continue
                items.append(normalized)

            if payload.get("newStartPageToken"):
                new_start_token = str(payload["newStartPageToken"])
            page_token = payload.get("nextPageToken")

        return SyncBatch(
            items=items,
            next_page_token=new_start_token,
            incremental=True,
        )

    def fetch_file_bytes(self, item: RemoteFileItem) -> bytes:
        try:
            with httpx.Client(
                timeout=60.0, transport=self.transport, follow_redirects=True
            ) as client:
                if item.is_google_native and item.export_mime:
                    url = f"{DRIVE_FILES_URL}/{item.external_id}/export"
                    resp = client.get(
                        url,
                        headers=self._headers(),
                        params={"mimeType": item.export_mime},
                    )
                else:
                    url = f"{DRIVE_FILES_URL}/{item.external_id}"
                    resp = client.get(
                        url,
                        headers=self._headers(),
                        params={"alt": "media"},
                    )
                resp.raise_for_status()
                return resp.content
        except httpx.HTTPError as exc:
            raise ConnectorError(
                f"Failed to download Drive file '{item.name}': {exc}"
            ) from exc

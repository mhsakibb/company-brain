"""HTTP client for docling-serve extraction with OCR and table parsing."""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.config import Settings, get_settings


class DoclingError(RuntimeError):
    """Raised when Docling fails to convert a document."""


@dataclass
class ExtractedBlock:
    """One extracted text or table block tied to a specific page number."""

    page: int
    heading: str
    text: str
    table_data: dict[str, Any] | None = None


@dataclass
class ExtractedDocument:
    """Structured extraction output returned by DoclingClient."""

    pages: int
    blocks: list[ExtractedBlock] = field(default_factory=list)
    raw_markdown: str = ""


def _table_grid_to_rows(table_obj: dict[str, Any]) -> list[list[str]]:
    """Extract cell text rows from a Docling table object."""
    grid = table_obj.get("data", {}).get("grid") or []
    rows: list[list[str]] = []
    for row in grid:
        if isinstance(row, list):
            rows.append([str(cell.get("text", "")).strip() for cell in row])
    return rows


def _rows_to_markdown(rows: list[list[str]]) -> str:
    """Format table rows as a compact Markdown pipe table."""
    if not rows:
        return ""
    header = " | ".join(rows[0])
    divider = " | ".join("---" for _ in rows[0])
    body = [" | ".join(r) for r in rows[1:]]
    return "\n".join([f"| {header} |", f"| {divider} |", *[f"| {b} |" for b in body]])


def parse_docling_response(
    payload: dict[str, Any], filename: str
) -> ExtractedDocument:
    """Parse docling-serve JSON/Markdown payload into page-ordered blocks."""
    doc_payload = payload.get("document") or payload
    md_content = str(doc_payload.get("md_content") or "").strip()
    json_content = doc_payload.get("json_content")

    if not isinstance(json_content, dict):
        fallback_text = md_content or f"Extracted content from {filename}."
        return ExtractedDocument(
            pages=1,
            blocks=[
                ExtractedBlock(
                    page=1,
                    heading=filename,
                    text=fallback_text,
                )
            ],
            raw_markdown=md_content,
        )

    pages_meta = json_content.get("pages") or {}
    total_pages = max(1, len(pages_meta)) if isinstance(pages_meta, dict) else 1

    blocks: list[ExtractedBlock] = []
    current_heading = filename

    for item in json_content.get("texts") or []:
        text_val = str(item.get("text") or "").strip()
        if not text_val:
            continue

        label = str(item.get("label") or "").lower()
        prov = item.get("prov") or []
        page_no = int(prov[0].get("page_no", 1)) if prov else 1
        total_pages = max(total_pages, page_no)

        if "header" in label or label == "title":
            current_heading = text_val[:240]
            continue

        blocks.append(
            ExtractedBlock(
                page=page_no,
                heading=current_heading,
                text=text_val,
            )
        )

    for table in json_content.get("tables") or []:
        rows = _table_grid_to_rows(table)
        if not rows:
            continue
        prov = table.get("prov") or []
        page_no = int(prov[0].get("page_no", 1)) if prov else 1
        total_pages = max(total_pages, page_no)
        md_table = _rows_to_markdown(rows)
        blocks.append(
            ExtractedBlock(
                page=page_no,
                heading=current_heading,
                text=md_table,
                table_data={"page": page_no, "rows": rows},
            )
        )

    blocks.sort(key=lambda b: b.page)

    if not blocks and md_content:
        blocks.append(ExtractedBlock(page=1, heading=filename, text=md_content))

    return ExtractedDocument(
        pages=total_pages,
        blocks=blocks,
        raw_markdown=md_content,
    )


class DoclingClient:
    """HTTP wrapper around docling-serve conversion endpoints."""

    def __init__(
        self,
        settings: Settings | None = None,
        timeout_seconds: float = 180.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    def convert_bytes(
        self, filename: str, file_bytes: bytes, mime: str
    ) -> ExtractedDocument:
        """Send file bytes to docling-serve and return page-aware blocks."""
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext in {"txt", "md", "csv"}:
            text_body = file_bytes.decode("utf-8", errors="replace").strip()
            if text_body:
                return ExtractedDocument(
                    pages=1,
                    blocks=[
                        ExtractedBlock(
                            page=1,
                            heading=filename,
                            text=text_body,
                        )
                    ],
                    raw_markdown=text_body,
                )

        base_url = self.settings.docling_url.rstrip("/")

        try:
            with httpx.Client(
                timeout=self.timeout_seconds, transport=self.transport
            ) as client:
                file_resp = client.post(
                    f"{base_url}/v1/convert/file",
                    files={"files": (filename, file_bytes, mime)},
                    data={
                        "to_formats": ["json", "md"],
                        "do_ocr": "true",
                    },
                )

                if file_resp.status_code == 404:
                    b64_data = base64.b64encode(file_bytes).decode("ascii")
                    src_resp = client.post(
                        f"{base_url}/v1/convert/source",
                        json={
                            "sources": [
                                {
                                    "kind": "file",
                                    "base64_string": b64_data,
                                    "filename": filename,
                                }
                            ],
                            "options": {
                                "to_formats": ["json", "md"],
                                "do_ocr": True,
                            },
                        },
                    )
                    src_resp.raise_for_status()
                    return parse_docling_response(src_resp.json(), filename)

                file_resp.raise_for_status()
                return parse_docling_response(file_resp.json(), filename)
        except httpx.HTTPError as exc:
            raise DoclingError(
                f"Docling conversion failed for {filename}: {exc}"
            ) from exc

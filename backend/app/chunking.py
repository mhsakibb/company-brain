"""Structure-aware and page-aware chunking preserving headings and tables."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.docling_client import ExtractedBlock, ExtractedDocument


@dataclass(frozen=True)
class ChunkDraft:
    """One chunk ready to persist into PostgreSQL and vector storage."""

    id: str
    page: int
    heading: str
    text: str
    tables_json: list[dict[str, Any]] = field(default_factory=list)


def _split_long_prose(text: str, max_chars: int, overlap: int) -> list[str]:
    """Split long prose paragraphs on sentence/whitespace boundaries."""
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return [cleaned] if cleaned else []

    slices: list[str] = []
    start = 0
    step_back = min(overlap, max_chars // 3)

    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        if end < len(cleaned):
            split_at = cleaned.rfind(". ", start + max_chars // 2, end)
            if split_at != -1:
                end = split_at + 1
            else:
                space_at = cleaned.rfind(" ", start + max_chars // 2, end)
                if space_at != -1:
                    end = space_at

        piece = cleaned[start:end].strip()
        if piece:
            slices.append(piece)

        if end >= len(cleaned):
            break
        start = max(start + 1, end - step_back)

    return slices


def chunk_extracted_document(
    extracted: ExtractedDocument,
    checksum: str,
    max_chars: int = 1100,
    overlap: int = 150,
) -> list[ChunkDraft]:
    """Split extracted blocks into page-preserving chunks without breaking tables."""
    if not extracted.blocks:
        return []

    grouped_by_page: dict[int, list[ExtractedBlock]] = {}
    for block in extracted.blocks:
        grouped_by_page.setdefault(block.page, []).append(block)

    chunk_prefix = checksum[:12]
    chunks: list[ChunkDraft] = []

    for page_no in sorted(grouped_by_page.keys()):
        page_blocks = grouped_by_page[page_no]
        buffer_heading = page_blocks[0].heading
        buffer_parts: list[str] = []
        buffer_tables: list[dict[str, Any]] = []
        page_chunk_idx = 1

        def flush_buffer() -> None:
            nonlocal page_chunk_idx, buffer_parts, buffer_tables
            combined = "\n\n".join(part for part in buffer_parts if part).strip()
            if not combined:
                buffer_parts = []
                buffer_tables = []
                return

            chunks.append(
                ChunkDraft(
                    id=f"{chunk_prefix}-p{page_no}-c{page_chunk_idx}",
                    page=page_no,
                    heading=buffer_heading,
                    text=combined,
                    tables_json=list(buffer_tables),
                )
            )
            page_chunk_idx += 1
            buffer_parts = []
            buffer_tables = []

        for block in page_blocks:
            # Keep tables whole and start a fresh chunk if buffer would overflow
            if block.table_data is not None:
                projected_len = len("\n\n".join(buffer_parts)) + len(block.text)
                if buffer_parts and projected_len > max_chars:
                    flush_buffer()
                    buffer_heading = block.heading
                buffer_parts.append(block.text)
                buffer_tables.append(block.table_data)
                continue

            if block.heading != buffer_heading and buffer_parts:
                flush_buffer()
                buffer_heading = block.heading

            for piece in _split_long_prose(
                block.text, max_chars=max_chars, overlap=overlap
            ):
                projected_len = len("\n\n".join(buffer_parts)) + len(piece)
                if buffer_parts and projected_len > max_chars:
                    flush_buffer()
                    buffer_heading = block.heading
                buffer_parts.append(piece)

        flush_buffer()

    return chunks

# Company Brain — Architecture & Design Decisions

## System Architecture

```mermaid
flowchart LR
    U[User Browser\nReact SPA :5173] -->|HTTPS / Cookie + JWT| API[FastAPI API :8000]
    API -->|Auth, Metadata, FTS, Telemetry| PG[(PostgreSQL 16\n+ tsvector GIN)]
    API -->|ACL-Filtered Vector Search| QD[(Qdrant :6333)]
    API -->|PDF/DOCX/OCR Extraction| DOC[Docling Serve CPU :5001]
    API -->|Chat & Embeddings| LLM[Free LLM Provider\ngemini / groq / openrouter]
    API -->|stdio MCP| MCP[mcp-server-fetch]
    API -->|Google Drive v3| GD[Google Drive API]
    ST[Streamlit Dashboard :8501] -->|SQL Read| PG
```

## Core Design Decisions (ADRs)

1. **Provider-Agnostic `LLMClient` (`PROVIDER=gemini|groq|openrouter`):**
   - Uses `x-goog-api-key` header for Gemini (`gemini-3.5-flash-lite` + `gemini-embedding-001`), supporting both `AQ.` and `AIza` keys, with exponential backoff + jitter on HTTP `429`.
   - Observed free-tier limits (recorded 2026-12-11): Gemini free tier rate-limits burst embedding/chat calls per minute, mitigated by 20-chunk batching and PostgreSQL `embedding_cache` keyed by SHA-256 content hash.

2. **Pre-LLM ACL Filtering (Zero-Leak Isolation):**
   - Document ownership (`owner_id`) and `acl` are enforced directly inside Qdrant payload filters and PostgreSQL queries **before** any chunk text reaches the LLM prompt.

3. **Structure-Aware & Page-Aware Chunking:**
   - Custom chunker (`backend/app/chunking.py`) preserves `page_no`, active `heading`, and complete Markdown tables (`tables_json`) with deterministic chunk IDs instead of naive fixed-size splitting.

4. **Mandatory 3rd-Party MCP Server (`mcp-server-fetch`):**
   - Connected via official `mcp` `stdio_client` (`python -m mcp_server_fetch`) with zero paid API keys, `MAX_MCP_TOOL_CALLS=2`, and structured JSON call logging (`server_name`, `tool_name`, `latency_ms`, `status`).

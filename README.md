<div align="center">

# Company Brain

### An Agentic RAG Enterprise Knowledge Assistant (Version 2 — Full-Stack)

One permission-aware index across Google Drive, manual uploads, local fixtures, and MCP tools — delivering grounded answers with verifiable page-level citations.

</div>

---

## Architecture

```mermaid
flowchart LR
    UI[React SPA :5173] --> API[FastAPI :8000]
    API --> PG[(PostgreSQL 16 + tsvector)]
    API --> QD[(Qdrant :6333)]
    API --> DOC[Docling Serve CPU :5001]
    API --> LLM[Free LLM: Gemini / Groq / OpenRouter]
    API --> MCP[MCP: mcp-server-fetch]
    API --> GD[Google Drive API v3]
    ST[Streamlit Ops :8501] --> PG
```

See [docs/architecture.md](docs/architecture.md) for full ADRs and observed free-tier rate limits.

---

## Quickstart (Docker Compose — Fixture Mode, No OAuth Required)

1. **Copy environment template and add your free LLM key:**
   ```bash
   cp .env.example .env
   # Set GEMINI_API_KEY (free tier) or GROQ_API_KEY / OPENROUTER_API_KEY
   ```
2. **Start the full stack:**
   ```bash
   docker compose up --build -d
   ```
   *(For 8 GB RAM machines without the Streamlit dashboard, run `make up-lite`.)*
3. **Verify health:**
   - Web App: `http://localhost:5173`
   - FastAPI Swagger UI: `http://localhost:8000/docs` (`GET /health`)
   - Docling UI: `http://localhost:5001/ui`
   - Streamlit Operations Dashboard: `http://localhost:8501`
   - Qdrant Dashboard: `http://localhost:6333/dashboard`
4. **Sign up / Sign in & Sync Corpus:**
   - Create an account on `http://localhost:5173/register` and click **Sync corpus** in the sidebar to index the 20 synthetic Northwind Labs documents in `corpus/`.

---

## Mandatory MCP Server

- **Server:** Official `mcp-server-fetch` (`mcp-server-fetch==2026.12.11`) over `stdio` transport (`python -m mcp_server_fetch`).
- **API Key Required:** None (100% free).
- **Usage:** Questions in `/ask` containing URLs automatically invoke the `fetch` tool (capped at `MCP_MAX_TOOL_CALLS=2`), logging `server_name`, `tool_name`, `latency_ms`, and `status` as structured JSON on `stdout`.

---

## Evaluation & Commands

```bash
make up       # Build and start all services
make smoke    # Verify live chat() and embed() calls
make eval     # Run 20-question eval/questions.csv -> docs/eval-report.md
make lint     # Run flake8 across backend/app and backend/tests
make test     # Run pytest unit test suite
make reset    # Tear down containers and volumes
```

---

## Observed Free-Tier Provider Limits (2026-12-11)

- **Gemini (`gemini-3.5-flash-lite` + `gemini-embedding-001`):** Free tier supports `AQ.` and `AIza` keys via `x-goog-api-key`. Batch embedding (20 chunks/request) + SHA-256 `embedding_cache` keeps 20-doc indexing well below 300 calls; HTTP `429` triggers exponential backoff + jitter.
- **Groq (`llama-3.3-70b-versatile`):** Free fast chat fallback via `PROVIDER=groq` (paired with Gemini or local embeddings).
- **OpenRouter (`:free` models):** Free gateway fallback via `PROVIDER=openrouter`.

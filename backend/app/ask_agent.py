"""LangGraph grounded Q&A agent with citation verification and MCP tool calls."""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from typing import TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.llm_client import LLMClient, LLMClientError
from app.mcp_client import fetch_url_via_mcp
from app.models import Chunk, Document, QueryLog
from app.retrieval import RetrievalCandidate, hybrid_search
from app.schemas import (
    AskResponse,
    AskRetrievalMeta,
    CitationItem,
    McpCallRecord,
)
from app.vector_store import QdrantVectorStore

logger = logging.getLogger("company_brain")

URL_PATTERN = re.compile(r"https?://[^\s<>\"']+")
CITATION_PATTERN = re.compile(r"\[(\d+)\]")
QUERY_TOKEN_PATTERN = re.compile(r"[a-z0-9]{3,}")


class AskGraphState(TypedDict):
    """State passed across LangGraph nodes for a single /ask invocation."""

    question: str
    user_id: str
    top_k: int
    step: int
    max_steps: int
    urls: list[str]
    candidates: list[RetrievalCandidate]
    mcp_snippets: list[str]
    mcp_calls: list[McpCallRecord]
    answer: str
    status: str  # "grounded" | "refusal" | "no_access"
    citations: list[CitationItem]
    tokens: int
    model: str
    provider: str
    retry_hint: str
    error_code: int | None


def _has_restricted_match(db: Session, query: str, user_id: str) -> bool:
    """Return True only if another user's document matches >=2 query tokens."""
    tokens = list(dict.fromkeys(QUERY_TOKEN_PATTERN.findall(query.lower())))
    if not tokens:
        return False

    rows = db.execute(
        select(
            Chunk.text,
            Chunk.heading,
            Document.title,
            Document.owner_id,
            Document.acl,
        )
        .join(Document, Chunk.document_id == Document.id)
        .where(Document.status == "ready")
    ).all()

    needed = 1 if len(tokens) == 1 else 2
    for chunk_text, heading, title, owner_id, acl in rows:
        if owner_id == user_id or user_id in (acl or []):
            continue
        haystack = f"{title} {heading} {chunk_text}".lower()
        hits = sum(1 for tok in tokens if tok in haystack)
        if hits >= needed:
            return True
    return False


def _build_numbered_context(
    candidates: list[RetrievalCandidate], mcp_snippets: list[str]
) -> str:
    sections: list[str] = []
    for idx, c in enumerate(candidates, start=1):
        sections.append(
            f"[{idx}] Document: {c.doc_title} (Page {c.page})\n{c.snippet}"
        )
    for idx, snippet in enumerate(mcp_snippets, start=1):
        sections.append(f"[MCP-{idx}] External Web Fetch:\n{snippet}")
    return "\n\n".join(sections)


def _extract_valid_citations(
    answer: str, candidates: list[RetrievalCandidate]
) -> tuple[str, list[CitationItem]]:
    """Verify inline [n] markers against retrieved chunks; drop invalid ones."""
    seen: set[int] = set()
    valid_items: list[CitationItem] = []

    for match in CITATION_PATTERN.findall(answer):
        idx = int(match)
        if 1 <= idx <= len(candidates) and idx not in seen:
            seen.add(idx)
            c = candidates[idx - 1]
            valid_items.append(
                CitationItem(
                    index=idx,
                    doc_id=c.doc_id,
                    doc_title=c.doc_title,
                    page=c.page,
                    chunk_id=c.chunk_id,
                    snippet=c.snippet,
                    source_type=c.source_type,
                )
            )
        elif idx < 1 or idx > len(candidates):
            # Strip hallucinated out-of-range citation marker from answer text
            answer = answer.replace(f"[{idx}]", "").strip()

    return answer, valid_items


def run_ask_agent(
    *,
    db: Session,
    user_id: str,
    question: str,
    top_k: int = 5,
    llm_client: LLMClient | None = None,
    vector_store: QdrantVectorStore | None = None,
    settings: Settings | None = None,
) -> AskResponse:
    """Execute the LangGraph grounded Q&A workflow and persist query telemetry."""
    cfg = settings or get_settings()
    client = llm_client or LLMClient(settings=cfg)
    trace_id = str(uuid.uuid4())
    start_time = time.perf_counter()

    def retrieve_node(state: AskGraphState) -> dict:
        urls = URL_PATTERN.findall(state["question"])[: cfg.mcp_max_tool_calls]
        candidates = hybrid_search(
            db=db,
            query=state["question"],
            user_id=state["user_id"],
            top_k=state["top_k"],
            llm_client=client,
            vector_store=vector_store,
            settings=cfg,
        )

        if not candidates and not urls:
            if _has_restricted_match(db, state["question"], state["user_id"]):
                return {
                    "urls": [],
                    "candidates": [],
                    "status": "no_access",
                    "answer": (
                        "No access. The requested information belongs to another "
                        "user's private document."
                    ),
                    "citations": [],
                }
            return {
                "urls": [],
                "candidates": [],
                "status": "refusal",
                "answer": "I do not know.",
                "citations": [],
            }

        return {"urls": urls, "candidates": candidates}

    def route_after_retrieve(state: AskGraphState) -> str:
        if state.get("status") in {"no_access", "refusal"}:
            return END
        if state["urls"] and cfg.mcp_fetch_enabled:
            return "mcp_fetch"
        return "generate"

    def mcp_fetch_node(state: AskGraphState) -> dict:
        snippets: list[str] = list(state["mcp_snippets"])
        calls: list[McpCallRecord] = list(state["mcp_calls"])

        for url in state["urls"][: cfg.mcp_max_tool_calls]:
            if len(calls) >= cfg.mcp_max_tool_calls:
                break
            res = fetch_url_via_mcp(url, enabled=cfg.mcp_fetch_enabled)
            calls.append(
                McpCallRecord(
                    server_name=res.server_name,
                    tool_name=res.tool_name,
                    latency_ms=res.latency_ms,
                    status=res.status,
                )
            )
            if res.status == "ok" and res.content:
                snippets.append(f"URL: {url}\n{res.content}")

        if not state["candidates"] and not snippets:
            return {
                "mcp_snippets": snippets,
                "mcp_calls": calls,
                "status": "refusal",
                "answer": "I do not know.",
                "citations": [],
            }

        return {"mcp_snippets": snippets, "mcp_calls": calls}

    def route_after_mcp(state: AskGraphState) -> str:
        if state.get("status") == "refusal":
            return END
        return "generate"

    def generate_node(state: AskGraphState) -> dict:
        context_text = _build_numbered_context(
            state["candidates"], state["mcp_snippets"]
        )
        system_prompt = (
            "You are Company Brain. Answer the user's question ONLY using the "
            "numbered sources provided below. Cite every factual claim inline "
            "using [1], [2], etc. matching the source numbers. Do NOT invent "
            "facts or citations. If the sources do not contain the answer, "
            "reply with exactly: I do not know."
        )
        if state["retry_hint"]:
            system_prompt = f"{system_prompt}\n{state['retry_hint']}"

        user_prompt = f"Sources:\n{context_text}\n\nQuestion: {state['question']}"

        try:
            chat_res = client.chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=512,
            )
            return {
                "answer": chat_res.text,
                "tokens": state["tokens"] + chat_res.tokens,
                "model": chat_res.model,
                "provider": chat_res.provider,
                "step": state["step"] + 1,
            }
        except LLMClientError as exc:
            return {
                "answer": "I do not know.",
                "status": "refusal",
                "citations": [],
                "error_code": 502,
                "step": state["step"] + 1,
                "retry_hint": str(exc),
            }

    def verify_citations_node(state: AskGraphState) -> dict:
        if state.get("error_code"):
            return {"status": "refusal", "citations": []}

        raw_answer = state["answer"].strip()
        lower = raw_answer.lower()
        if lower.startswith("i do not know") or lower.startswith("i don't know"):
            return {
                "answer": "I do not know.",
                "status": "refusal",
                "citations": [],
            }

        cleaned_answer, valid_citations = _extract_valid_citations(
            raw_answer, state["candidates"]
        )

        # Grounded via MCP external fetch without internal document chunks
        if not state["candidates"] and state["mcp_snippets"]:
            return {
                "answer": cleaned_answer,
                "status": "grounded",
                "citations": [],
            }

        if not valid_citations:
            if state["step"] < state["max_steps"]:
                return {
                    "retry_hint": (
                        "IMPORTANT: Include explicit inline source numbers "
                        "like [1] matching the numbered sources."
                    )
                }
            return {
                "answer": "I do not know.",
                "status": "refusal",
                "citations": [],
            }

        return {
            "answer": cleaned_answer,
            "status": "grounded",
            "citations": valid_citations,
        }

    def route_after_verify(state: AskGraphState) -> str:
        if state.get("status") in {"grounded", "refusal", "no_access"}:
            return END
        if state["step"] < state["max_steps"]:
            return "generate"
        return END

    graph_builder = StateGraph(AskGraphState)
    graph_builder.add_node("retrieve", retrieve_node)
    graph_builder.add_node("mcp_fetch", mcp_fetch_node)
    graph_builder.add_node("generate", generate_node)
    graph_builder.add_node("verify_citations", verify_citations_node)

    graph_builder.set_entry_point("retrieve")
    graph_builder.add_conditional_edges("retrieve", route_after_retrieve)
    graph_builder.add_conditional_edges("mcp_fetch", route_after_mcp)
    graph_builder.add_edge("generate", "verify_citations")
    graph_builder.add_conditional_edges("verify_citations", route_after_verify)

    graph = graph_builder.compile()

    initial_state: AskGraphState = {
        "question": question,
        "user_id": user_id,
        "top_k": top_k,
        "step": 0,
        "max_steps": 2,
        "urls": [],
        "candidates": [],
        "mcp_snippets": [],
        "mcp_calls": [],
        "answer": "",
        "status": "",
        "citations": [],
        "tokens": 0,
        "model": cfg.gemini_chat_model,
        "provider": cfg.provider,
        "retry_hint": "",
        "error_code": None,
    }

    final_state = graph.invoke(initial_state)
    latency_ms = int((time.perf_counter() - start_time) * 1000)

    candidates: list[RetrievalCandidate] = final_state["candidates"]
    citations: list[CitationItem] = final_state["citations"]
    status_val = final_state["status"] or "refusal"
    top_doc = citations[0].doc_title if citations else None
    missing_citation = status_val == "grounded" and len(citations) == 0 and bool(
        candidates
    )

    # Persist structured telemetry to PostgreSQL for Operations & Streamlit
    db.add(
        QueryLog(
            trace_id=trace_id,
            user_id=user_id,
            question=question,
            top_document=top_doc,
            citation_count=len(citations),
            missing_citation=missing_citation,
            retrieval_count=len(candidates),
            latency_ms=latency_ms,
            tokens=final_state["tokens"],
            model=final_state["model"],
            provider=final_state["provider"],
            error_code=final_state["error_code"],
        )
    )
    db.commit()

    # Emit structured JSON log line to stdout (Section 10)
    logger.info(
        json.dumps(
            {
                "event": "ask_completed",
                "trace_id": trace_id,
                "question": question,
                "latency_ms": latency_ms,
                "token_count": final_state["tokens"],
                "model": final_state["model"],
                "provider": final_state["provider"],
                "retrieved_chunk_ids": [c.chunk_id for c in candidates],
                "citation_count": len(citations),
                "mcp_calls": len(final_state["mcp_calls"]),
                "error_code": final_state["error_code"],
            }
        )
    )

    sources_used = sorted({c.source_type for c in citations})
    return AskResponse(
        trace_id=trace_id,
        answer=final_state["answer"],
        status=status_val,
        citations=citations,
        retrieval_meta=AskRetrievalMeta(
            retrieval="dense + keyword",
            fusion=f"RRF, top {top_k}",
            chunks_used=f"{len(citations)} of {len(candidates)}",
            permission="owner only",
            latency_ms=latency_ms,
            tokens=final_state["tokens"],
            model=final_state["model"],
            provider=final_state["provider"],
            sources_used=sources_used,
            mcp_calls=final_state["mcp_calls"],
        ),
    )

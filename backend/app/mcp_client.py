"""MCP client wrapper connecting to the official mcp-server-fetch server."""

from __future__ import annotations

import asyncio
import importlib
import json
import logging
import sys
import time
from dataclasses import dataclass

logger = logging.getLogger("company_brain")

MCP_SERVER_NAME = "mcp-server-fetch"
MCP_TOOL_NAME = "fetch"


@dataclass(frozen=True)
class McpToolResult:
    """Normalized result + telemetry from one MCP tool call."""

    server_name: str
    tool_name: str
    content: str
    latency_ms: int
    status: str  # "ok" | "error" | "disabled"


async def _call_fetch_stdio(url: str, max_length: int) -> str:
    """Spawn `python -m mcp_server_fetch` over stdio and invoke `fetch`."""
    mcp_mod = importlib.import_module("mcp")
    mcp_stdio = importlib.import_module("mcp.client.stdio")

    server_params = mcp_stdio.StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server_fetch"],
        env=None,
    )

    async with mcp_stdio.stdio_client(server_params) as (read_stream, write_stream):
        async with mcp_mod.ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                MCP_TOOL_NAME,
                arguments={"url": url, "max_length": max_length},
            )
            parts: list[str] = []
            for item in getattr(result, "content", []) or []:
                text_val = getattr(item, "text", None)
                if text_val:
                    parts.append(str(text_val))
            return "\n".join(parts).strip()


def fetch_url_via_mcp(
    url: str,
    *,
    enabled: bool = True,
    max_length: int = 2500,
) -> McpToolResult:
    """Invoke the third-party mcp-server-fetch tool and log telemetry."""
    if not enabled:
        return McpToolResult(
            server_name=MCP_SERVER_NAME,
            tool_name=MCP_TOOL_NAME,
            content="",
            latency_ms=0,
            status="disabled",
        )

    start = time.perf_counter()
    status = "ok"
    content = ""

    try:
        content = asyncio.run(_call_fetch_stdio(url, max_length=max_length))
        if not content:
            status = "empty"
    except Exception as exc:
        status = "error"
        content = f"MCP fetch failed for {url}: {exc}"
    finally:
        latency_ms = int((time.perf_counter() - start) * 1000)
        logger.info(
            json.dumps(
                {
                    "event": "mcp_tool_call",
                    "server_name": MCP_SERVER_NAME,
                    "tool_name": MCP_TOOL_NAME,
                    "url": url,
                    "latency_ms": latency_ms,
                    "status": status,
                }
            )
        )

    return McpToolResult(
        server_name=MCP_SERVER_NAME,
        tool_name=MCP_TOOL_NAME,
        content=content,
        latency_ms=latency_ms,
        status=status,
    )

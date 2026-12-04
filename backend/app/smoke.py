"""Smoke test verifying one chat() call and one embed() call."""

from __future__ import annotations

import sys

from app.config import get_settings
from app.llm_client import LLMClient, LLMClientError


def run_smoke_test() -> int:
    """Execute one chat call and one embedding call from the configured provider."""
    settings = get_settings()
    client = LLMClient(settings=settings)

    print(
        f"[smoke] Active provider={settings.provider}, "
        f"embedding_provider={settings.embedding_provider}"
    )

    try:
        chat_result = client.chat(
            messages=[
                {
                    "role": "user",
                    "content": "Reply with exactly two words: Brain ready.",
                }
            ],
            temperature=0.0,
            max_tokens=32,
        )
        print(
            f"[smoke] chat() ok | model={chat_result.model} | "
            f"latency={chat_result.latency_ms}ms | tokens={chat_result.tokens} | "
            f"reply={chat_result.text!r}"
        )

        vectors = client.embed(["Northwind Labs travel and expense policy"])
        if not vectors or not vectors[0]:
            print("[smoke] embed() returned an empty vector.", file=sys.stderr)
            return 1

        print(f"[smoke] embed() ok | embedding_vector_length={len(vectors[0])}")
        return 0
    except LLMClientError as exc:
        print(f"[smoke] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(run_smoke_test())

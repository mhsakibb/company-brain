"""Unit tests for Step 1 configuration, LLMClient, and /health endpoint."""

from __future__ import annotations

from unittest.mock import patch

from app.config import Settings
from app.llm_client import LLMClient
from app.main import health, root


def test_settings_provider_selection() -> None:
    """Settings should switch providers via env values without code changes."""
    groq_settings = Settings(provider="groq", groq_api_key="test-key")
    assert groq_settings.provider == "groq"
    assert groq_settings.groq_chat_model == "llama-3.3-70b-versatile"


def test_llm_client_chat_and_embed_gemini_mocked() -> None:
    """LLMClient.chat() and embed() should parse Gemini payloads cleanly."""
    settings = Settings(provider="gemini", gemini_api_key="fake-key")
    client = LLMClient(settings=settings)

    mock_chat_payload = {
        "candidates": [{"content": {"parts": [{"text": "Brain ready."}]}}],
        "usageMetadata": {"totalTokenCount": 14},
    }
    mock_embed_payload = {"embeddings": [{"values": [0.1, 0.2, 0.3, 0.4]}]}

    with patch.object(
        client,
        "_post_with_retry",
        side_effect=[mock_chat_payload, mock_embed_payload],
    ):
        chat_res = client.chat([{"role": "user", "content": "Hello"}])
        vectors = client.embed(["Test chunk"])

    assert chat_res.text == "Brain ready."
    assert chat_res.tokens == 14
    assert len(vectors) == 1
    assert len(vectors[0]) == 4


def test_llm_client_sends_x_goog_api_key_header_for_aq_keys() -> None:
    """AQ. keys should pass x-goog-api-key header to generativelanguage API."""
    settings = Settings(provider="gemini", gemini_api_key="AQ.fake_auth_key")
    client = LLMClient(settings=settings)

    mock_chat_payload = {
        "candidates": [{"content": {"parts": [{"text": "Brain ready."}]}}],
        "usageMetadata": {"totalTokenCount": 10},
    }
    mock_embed_payload = {"embeddings": [{"values": [0.5, 0.6, 0.7]}]}

    with patch.object(
        client,
        "_post_with_retry",
        side_effect=[mock_chat_payload, mock_embed_payload],
    ) as mock_post:
        chat_res = client.chat([{"role": "user", "content": "Hello"}])
        vectors = client.embed(["Test chunk"])

    assert "generativelanguage.googleapis.com" in mock_post.call_args_list[0].args[0]
    assert (
        mock_post.call_args_list[0].kwargs["headers"]["x-goog-api-key"]
        == "AQ.fake_auth_key"
    )
    assert (
        mock_post.call_args_list[1].kwargs["headers"]["x-goog-api-key"]
        == "AQ.fake_auth_key"
    )
    assert chat_res.text == "Brain ready."
    assert vectors == [[0.5, 0.6, 0.7]]


def test_health_endpoint_reports_dependencies() -> None:
    """GET /health should return status and dependency details."""
    with (
        patch("app.main.check_postgres", return_value=(True, "ok")),
        patch("app.main.check_qdrant", return_value=(True, "ok")),
        patch("app.main.check_docling", return_value=(True, "ok")),
    ):
        body = health()

    assert root()["service"] == "company-brain-api"
    assert body["status"] == "ok"
    assert body["services"]["postgres"]["ok"] is True
    assert body["services"]["qdrant"]["ok"] is True
    assert body["services"]["docling"]["ok"] is True

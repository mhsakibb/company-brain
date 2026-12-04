"""Provider-independent LLMClient supporting Gemini, Groq, and OpenRouter."""

from __future__ import annotations

import importlib
import random
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import Settings, get_settings


@dataclass(frozen=True)
class ChatResult:
    """Normalized chat response returned by LLMClient.chat()."""

    text: str
    provider: str
    model: str
    tokens: int
    latency_ms: int


class LLMClientError(RuntimeError):
    """Raised when an LLM or embedding request fails after retries."""


class LLMClient:
    """Unified chat() and embed() client with HTTP 429 exponential backoff."""

    GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
    GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
    OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(
        self,
        settings: Settings | None = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
    ) -> None:
        self.settings = settings or get_settings()
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 512,
    ) -> ChatResult:
        """Send a chat completion request to the configured PROVIDER."""
        provider = self.settings.provider
        start = time.perf_counter()

        if provider == "gemini":
            text, model, tokens = self._chat_gemini(messages, temperature, max_tokens)
        elif provider == "groq":
            text, model, tokens = self._chat_openai_compatible(
                url=self.GROQ_CHAT_URL,
                api_key=self.settings.groq_api_key,
                model=self.settings.groq_chat_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                provider_name="groq",
            )
        elif provider == "openrouter":
            text, model, tokens = self._chat_openai_compatible(
                url=self.OPENROUTER_CHAT_URL,
                api_key=self.settings.openrouter_api_key,
                model=self.settings.openrouter_chat_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                provider_name="openrouter",
                extra_headers={
                    "HTTP-Referer": "http://localhost:5173",
                    "X-Title": "Company Brain",
                },
            )
        else:
            raise LLMClientError(f"Unsupported chat provider: {provider}")

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return ChatResult(
            text=text,
            provider=provider,
            model=model,
            tokens=tokens,
            latency_ms=elapsed_ms,
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate dense embedding vectors for a batch of texts."""
        if not texts:
            return []

        if self.settings.embedding_provider == "gemini":
            return self._embed_gemini(texts)

        if self.settings.embedding_provider == "local":
            return self._embed_local(texts)

        raise LLMClientError(
            f"Unsupported embedding provider: {self.settings.embedding_provider}"
        )

    def _post_with_retry(
        self,
        url: str,
        payload: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Execute POST request with exponential backoff + jitter on HTTP 429."""
        last_error: Exception | None = None

        with httpx.Client(timeout=self.timeout_seconds) as client:
            for attempt in range(self.max_retries + 1):
                try:
                    response = client.post(url, json=payload, headers=headers)
                    if response.status_code == 429 and attempt < self.max_retries:
                        delay = (2**attempt) + random.uniform(0.1, 0.75)
                        time.sleep(delay)
                        continue
                    response.raise_for_status()
                    return response.json()
                except httpx.HTTPStatusError as exc:
                    last_error = exc
                    if (
                        exc.response.status_code == 429
                        and attempt < self.max_retries
                    ):
                        delay = (2**attempt) + random.uniform(0.1, 0.75)
                        time.sleep(delay)
                        continue
                    raise LLMClientError(
                        f"HTTP {exc.response.status_code}: {exc.response.text}"
                    ) from exc
                except httpx.RequestError as exc:
                    last_error = exc
                    if attempt < self.max_retries:
                        time.sleep((2**attempt) + random.uniform(0.1, 0.5))
                        continue
                    raise LLMClientError(f"Network error: {exc}") from exc

        raise LLMClientError(f"Request failed after retries: {last_error}")

    def _chat_gemini(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> tuple[str, str, int]:
        api_key = self.settings.gemini_api_key.strip()
        if not api_key:
            raise LLMClientError(
                "GEMINI_API_KEY is missing. Add it to .env from Google AI Studio."
            )

        model = self.settings.gemini_chat_model
        url = f"{self.GEMINI_BASE_URL}/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        }

        system_parts: list[dict[str, str]] = []
        contents: list[dict[str, Any]] = []

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                system_parts.append({"text": content})
            else:
                gemini_role = "model" if role == "assistant" else "user"
                contents.append({"role": gemini_role, "parts": [{"text": content}]})

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": system_parts}

        data = self._post_with_retry(url, payload, headers=headers)
        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMClientError(f"Empty Gemini response: {data}")

        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in parts).strip()
        tokens = int(data.get("usageMetadata", {}).get("totalTokenCount", 0))
        return text, model, tokens

    def _chat_openai_compatible(
        self,
        url: str,
        api_key: str,
        model: str,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        provider_name: str,
        extra_headers: dict[str, str] | None = None,
    ) -> tuple[str, str, int]:
        if not api_key.strip():
            raise LLMClientError(
                f"{provider_name.upper()}_API_KEY is missing in .env."
            )

        headers = {
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        data = self._post_with_retry(url, payload, headers=headers)
        choices = data.get("choices") or []
        if not choices:
            raise LLMClientError(f"Empty {provider_name} response: {data}")

        text = str(choices[0].get("message", {}).get("content", "")).strip()
        tokens = int(data.get("usage", {}).get("total_tokens", 0))
        return text, model, tokens

    def _embed_gemini(self, texts: list[str]) -> list[list[float]]:
        api_key = self.settings.gemini_api_key.strip()
        if not api_key:
            raise LLMClientError(
                "GEMINI_API_KEY is required for Gemini embeddings. Add it to .env."
            )

        model = self.settings.gemini_embed_model
        url = f"{self.GEMINI_BASE_URL}/models/{model}:batchEmbedContents"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        }
        payload = {
            "requests": [
                {
                    "model": f"models/{model}",
                    "content": {"parts": [{"text": text}]},
                }
                for text in texts
            ]
        }

        data = self._post_with_retry(url, payload, headers=headers)
        embeddings = data.get("embeddings") or []
        return [item.get("values", []) for item in embeddings]

    def _embed_local(self, texts: list[str]) -> list[list[float]]:
        try:
            st_module = importlib.import_module("sentence_transformers")
        except ImportError as exc:
            raise LLMClientError(
                "Local embeddings require sentence-transformers, or set "
                "EMBEDDING_PROVIDER=gemini in .env."
            ) from exc

        model = st_module.SentenceTransformer("all-MiniLM-L6-v2")
        vectors = model.encode(texts, normalize_embeddings=True)
        return [vector.tolist() for vector in vectors]

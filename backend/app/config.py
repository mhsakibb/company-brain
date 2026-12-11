"""Environment-driven application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ChatProvider = Literal["gemini", "groq", "openrouter"]
EmbeddingProvider = Literal["gemini", "local"]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    log_level: str = "INFO"
    secret_key: str = "change-me-in-local-env"
    session_expire_hours: int = 24
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    corpus_dir: str = "/app/corpus"

    # Google OAuth & Drive (Step 2 & Step 4)
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/auth/google/callback"
    google_drive_folder_id: str = ""

    # MCP Integration (Step 6)
    mcp_fetch_enabled: bool = True
    mcp_max_tool_calls: int = 2

    # Provider selection (switch via PROVIDER in .env without code changes)
    provider: ChatProvider = "gemini"
    embedding_provider: EmbeddingProvider = "gemini"

    # Gemini (free tier)
    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.5-flash-lite"
    gemini_embed_model: str = "gemini-embedding-001"

    # Groq (free tier)
    groq_api_key: str = ""
    groq_chat_model: str = "llama-3.3-70b-versatile"

    # OpenRouter (free tier)
    openrouter_api_key: str = ""
    openrouter_chat_model: str = "meta-llama/llama-3.3-70b-instruct:free"

    # Stateful services
    database_url: str = Field(
        default="postgresql+psycopg2://brain:brain_dev_password@postgres:5432/company_brain"  # noqa: E501
    )
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "company_brain_chunks"
    docling_url: str = "http://docling:5001"

    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()

"""Validated configuration. Secrets are never returned to the interface."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def _config_value(name: str, default: str = "") -> str:
    """Read environment configuration first, then Streamlit Community Cloud secrets."""
    env_value = os.getenv(name)
    if env_value and env_value.strip():
        return env_value
    try:
        import streamlit as st
        from streamlit.errors import StreamlitSecretNotFoundError

        try:
            return st.secrets.get(name, default)
        except StreamlitSecretNotFoundError:
            return default
    except ImportError:
        return default


class CompanyIQError(Exception):
    """A safe, user-facing error without provider payloads or credentials."""


class ConfigurationError(CompanyIQError):
    pass


class DocumentError(CompanyIQError):
    pass


class DuplicateDocumentError(DocumentError):
    pass


class ProviderError(CompanyIQError):
    pass


class UsageLimitError(CompanyIQError):
    pass


@dataclass(frozen=True)
class Settings:
    api_key: str = field(default="", repr=False)
    gemini_api_key: str = field(default="", repr=False)
    provider: str = "gemini"
    chat_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-2"
    data_dir: Path = ROOT / ".data"
    max_upload_mb: int = 20
    max_pages: int = 200
    max_documents: int = 30
    chunk_size: int = 1200
    chunk_overlap: int = 180
    top_k: int = 5
    min_similarity: float = 0.30
    session_daily_question_limit: int = 10
    global_daily_question_limit: int = 30
    session_daily_embedding_chunk_limit: int = 250
    global_daily_embedding_chunk_limit: int = 500
    session_retention_days: int = 30

    @classmethod
    def from_env(cls) -> "Settings":
        try:
            provider = _config_value("AI_PROVIDER", "gemini").strip().lower()
            if provider not in {"gemini", "openai"}:
                raise ValueError
            legacy_provider = provider == "openai"
            settings = cls(
                api_key=_config_value("OPENAI_API_KEY").strip(),
                gemini_api_key=_config_value("GEMINI_API_KEY").strip(),
                provider=provider,
                chat_model=_config_value(
                    "OPENAI_CHAT_MODEL" if legacy_provider else "GEMINI_CHAT_MODEL",
                    "gpt-4o-mini" if legacy_provider else "gemini-3.5-flash-lite",
                ),
                embedding_model=_config_value(
                    "OPENAI_EMBEDDING_MODEL" if legacy_provider else "GEMINI_EMBEDDING_MODEL",
                    "text-embedding-3-small" if legacy_provider else "gemini-embedding-2",
                ),
                data_dir=Path(_config_value("COMPANYIQ_DATA_DIR", str(ROOT / ".data"))),
                chunk_size=int(_config_value("CHUNK_SIZE", "1200")),
                chunk_overlap=int(_config_value("CHUNK_OVERLAP", "180")),
                top_k=int(_config_value("RETRIEVAL_TOP_K", "5")),
                min_similarity=float(_config_value("MIN_SIMILARITY", "0.30")),
                session_daily_question_limit=int(_config_value("SESSION_DAILY_QUESTION_LIMIT", "10")),
                global_daily_question_limit=int(_config_value("GLOBAL_DAILY_QUESTION_LIMIT", "30")),
                session_daily_embedding_chunk_limit=int(
                    _config_value("SESSION_DAILY_EMBEDDING_CHUNK_LIMIT", "250")
                ),
                global_daily_embedding_chunk_limit=int(
                    _config_value("GLOBAL_DAILY_EMBEDDING_CHUNK_LIMIT", "500")
                ),
                session_retention_days=int(_config_value("SESSION_RETENTION_DAYS", "30")),
            )
            settings.validate_chunking(settings.chunk_size, settings.chunk_overlap)
            if not 1 <= settings.top_k <= 12 or not 0 <= settings.min_similarity <= 1:
                raise ValueError
            limits = (
                settings.session_daily_question_limit,
                settings.global_daily_question_limit,
                settings.session_daily_embedding_chunk_limit,
                settings.global_daily_embedding_chunk_limit,
            )
            if any(not 1 <= limit <= 100_000 for limit in limits):
                raise ValueError
            if not 1 <= settings.session_retention_days <= 3650:
                raise ValueError
            return settings
        except (TypeError, ValueError):
            raise ConfigurationError(
                "Invalid provider or configuration. Set AI_PROVIDER to gemini or openai; "
                "check chunk size/overlap, retrieval top-k (1–12), similarity (0–1), "
                "daily usage limits, and session retention days."
            ) from None

    @staticmethod
    def validate_chunking(size: int, overlap: int) -> None:
        if not 300 <= size <= 3000 or not 0 <= overlap < size // 2:
            raise DocumentError("Use a chunk size of 300–3000 and overlap less than half the chunk size.")

    @property
    def configured(self) -> bool:
        return bool(self.gemini_api_key if self.provider == "gemini" else self.api_key)

    @property
    def api_key_name(self) -> str:
        return "GEMINI_API_KEY" if self.provider == "gemini" else "OPENAI_API_KEY"

    @property
    def provider_name(self) -> str:
        return "Gemini" if self.provider == "gemini" else "OpenAI"

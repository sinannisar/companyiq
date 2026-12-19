"""Validated configuration. Secrets are never returned to the interface."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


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

    @classmethod
    def from_env(cls) -> "Settings":
        try:
            provider = os.getenv("AI_PROVIDER", "gemini").strip().lower()
            if provider not in {"gemini", "openai"}:
                raise ValueError
            legacy_provider = provider == "openai"
            settings = cls(
                api_key=os.getenv("OPENAI_API_KEY", "").strip(),
                gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
                provider=provider,
                chat_model=os.getenv(
                    "OPENAI_CHAT_MODEL" if legacy_provider else "GEMINI_CHAT_MODEL",
                    "gpt-4o-mini" if legacy_provider else "gemini-3.5-flash-lite",
                ),
                embedding_model=os.getenv(
                    "OPENAI_EMBEDDING_MODEL" if legacy_provider else "GEMINI_EMBEDDING_MODEL",
                    "text-embedding-3-small" if legacy_provider else "gemini-embedding-2",
                ),
                data_dir=Path(os.getenv("COMPANYIQ_DATA_DIR", str(ROOT / ".data"))),
                chunk_size=int(os.getenv("CHUNK_SIZE", "1200")),
                chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "180")),
                top_k=int(os.getenv("RETRIEVAL_TOP_K", "5")),
                min_similarity=float(os.getenv("MIN_SIMILARITY", "0.30")),
            )
            settings.validate_chunking(settings.chunk_size, settings.chunk_overlap)
            if not 1 <= settings.top_k <= 12 or not 0 <= settings.min_similarity <= 1:
                raise ValueError
            return settings
        except (TypeError, ValueError):
            raise ConfigurationError(
                "Invalid provider or configuration. Set AI_PROVIDER to gemini or openai; "
                "check chunk size/overlap, retrieval top-k (1–12), and similarity (0–1)."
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

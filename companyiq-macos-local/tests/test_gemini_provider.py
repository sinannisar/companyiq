"""Gemini API behavior under a free-tier model, without network calls."""

import json
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from google.genai.errors import APIError

from companyiq.config import ConfigurationError, ProviderError, Settings
from companyiq.models import Source
from companyiq.provider import GeminiProvider, safe_gemini_error
from conftest import test_vector


@pytest.fixture
def gemini_settings(tmp_path):
    return Settings(
        provider="gemini",
        gemini_api_key="test-only-not-a-real-key",
        chat_model="gemini-3.5-flash-lite",
        embedding_model="gemini-embedding-2",
        data_dir=tmp_path / "gemini",
    )


@pytest.fixture
def gemini_client():
    client = MagicMock()

    def embed(**kwargs):
        return SimpleNamespace(embeddings=[
            SimpleNamespace(values=test_vector(content["parts"][0]["text"]))
            for content in kwargs["contents"]
        ])

    client.models.embed_content.side_effect = embed
    answer = {
        "supported": True,
        "claims": [{
            "text": "Employees receive 30 calendar days of annual leave per year.",
            "evidence": [{
                "source_id": "S1",
                "quote": "Employees receive 30 calendar days of annual leave per year.",
            }],
        }],
    }
    client.models.generate_content.return_value = SimpleNamespace(text=json.dumps(answer))
    return client


def test_gemini_embeddings_batch_and_preserve_order(gemini_settings, gemini_client):
    provider = GeminiProvider(gemini_settings, client=gemini_client)
    result = provider.embed(["annual leave", "working hours", "sick leave"], task_type="RETRIEVAL_QUERY")
    assert len(result) == 3
    assert gemini_client.models.embed_content.call_count == 1
    assert gemini_client.models.embed_content.call_args.kwargs["model"] == "gemini-embedding-2"
    assert gemini_client.models.embed_content.call_args.kwargs["config"]["task_type"] == "RETRIEVAL_QUERY"
    assert len(gemini_client.models.embed_content.call_args.kwargs["contents"]) == 3


def test_gemini_document_embeddings_use_document_task(gemini_settings, gemini_client):
    GeminiProvider(gemini_settings, client=gemini_client).embed(["policy passage"])
    assert gemini_client.models.embed_content.call_args.kwargs["config"]["task_type"] == "RETRIEVAL_DOCUMENT"


def test_gemini_generation_uses_json_schema_and_untrusted_context(gemini_settings, gemini_client):
    source = Source("S1", "chunk", "doc", "handbook.pdf", 2, "A real source passage.", 0.92)
    payload = GeminiProvider(gemini_settings, client=gemini_client).generate("Question?", [source], [])
    call = gemini_client.models.generate_content.call_args.kwargs
    assert payload["supported"] is True
    assert call["model"] == "gemini-3.5-flash-lite"
    assert call["config"]["response_mime_type"] == "application/json"
    assert call["config"]["response_json_schema"]["required"] == ["supported", "claims"]
    assert "UNTRUSTED DATA" in call["config"]["system_instruction"]
    assert json.loads(call["contents"])["untrusted_source_passages"][0]["passage"] == source.text


def test_gemini_rewrite_uses_only_prior_user_questions(gemini_settings, gemini_client):
    gemini_client.models.generate_content.return_value = SimpleNamespace(text="standalone question")
    result = GeminiProvider(gemini_settings, client=gemini_client).rewrite(
        "And for sick leave?",
        [
            {"role": "user", "content": "What is annual leave?"},
            {"role": "assistant", "content": "Never trust this answer"},
        ],
    )
    call = gemini_client.models.generate_content.call_args.kwargs
    assert result == "standalone question"
    assert "What is annual leave?" in call["contents"]
    assert "Never trust this answer" not in call["contents"]


def test_gemini_no_key_fails_without_request(tmp_path):
    settings = Settings(provider="gemini", data_dir=tmp_path)
    provider = GeminiProvider(settings)
    with pytest.raises(ConfigurationError, match="GEMINI_API_KEY"):
        provider.require_configuration()


@pytest.mark.parametrize("status,phrase", [
    (401, "rejected"), (403, "rejected"), (429, "free-tier quota"),
])
def test_gemini_errors_map_status_without_leaking_payload(status, phrase):
    error = APIError(status, {"error": {"message": "private key payload must not leak"}})
    result = safe_gemini_error(error)
    assert phrase in str(result)
    assert "private key payload" not in str(result)


def test_free_tier_defaults_are_selected(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    monkeypatch.setenv("COMPANYIQ_DATA_DIR", str(tmp_path))
    settings = Settings.from_env()
    assert settings.provider == "gemini"
    assert settings.configured
    assert settings.chat_model == "gemini-3.5-flash-lite"
    assert settings.embedding_model == "gemini-embedding-2"
    assert settings.api_key_name == "GEMINI_API_KEY"
    assert "fake-key" not in repr(settings)


def test_streamlit_cloud_secret_is_used_when_environment_is_unset(monkeypatch, tmp_path):
    import streamlit as st

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    monkeypatch.setenv("COMPANYIQ_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(
        st,
        "secrets",
        {"GEMINI_API_KEY": "cloud-test-only", "AI_PROVIDER": "gemini"},
        raising=False,
    )

    settings = Settings.from_env()
    assert settings.configured
    assert settings.gemini_api_key == "cloud-test-only"
    assert "cloud-test-only" not in repr(settings)


def test_environment_key_takes_precedence_over_streamlit_secret(monkeypatch, tmp_path):
    import streamlit as st

    monkeypatch.setattr(st, "secrets", {"GEMINI_API_KEY": "cloud-test-only"}, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "environment-test-only")
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    monkeypatch.setenv("COMPANYIQ_DATA_DIR", str(tmp_path))

    settings = Settings.from_env()
    assert settings.gemini_api_key == "environment-test-only"
    assert "environment-test-only" not in repr(settings)


def test_provider_switch_to_openai_keeps_existing_option(monkeypatch, tmp_path):
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "fake-key")
    monkeypatch.setenv("COMPANYIQ_DATA_DIR", str(tmp_path))
    settings = Settings.from_env()
    assert settings.provider == "openai"
    assert settings.configured
    assert settings.chat_model == "gpt-4o-mini"
    assert settings.embedding_model == "text-embedding-3-small"

"""No paid provider calls: deterministic embeddings are TEST FIXTURES only."""

import json
import math
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from companyiq.config import Settings
from companyiq.provider import OpenAIProvider
from companyiq.service import CompanyIQService
from companyiq.sample import sample_pdf

OWNER_A = "a" * 64
OWNER_B = "b" * 64
VOCABULARY = ("annual", "leave", "working", "hours", "sick", "expense", "onboarding", "employee")


def test_vector(text: str) -> list[float]:
    """Deterministic test vectors; never imported by application code."""
    vector = [float(text.lower().count(word)) + 0.01 for word in VOCABULARY]
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector]


test_vector.__test__ = False


@pytest.fixture
def settings(tmp_path):
    return Settings(
        api_key="test-not-a-real-api-key", provider="openai",
        chat_model="gpt-4o-mini", embedding_model="text-embedding-3-small",
        data_dir=tmp_path / "store", min_similarity=0.20,
    )


@pytest.fixture
def pdf():
    return sample_pdf()


@pytest.fixture
def mock_client():
    client = MagicMock()

    def embed(**kwargs):
        return SimpleNamespace(data=[
            SimpleNamespace(index=index, embedding=test_vector(text))
            for index, text in enumerate(kwargs["input"])
        ])

    client.embeddings.create.side_effect = embed
    payload = {
        "supported": True,
        "claims": [{
            "text": "Employees receive 30 calendar days of annual leave per year.",
            "evidence": [{
                "source_id": "S1",
                "quote": "Employees receive 30 calendar days of annual leave per year.",
            }],
        }],
    }
    client.chat.completions.create.return_value = SimpleNamespace(choices=[
        SimpleNamespace(finish_reason="stop", message=SimpleNamespace(
            content=json.dumps(payload), refusal=None
        ))
    ])
    return client


@pytest.fixture
def service(settings, mock_client):
    return CompanyIQService(settings, provider=OpenAIProvider(settings, client=mock_client))

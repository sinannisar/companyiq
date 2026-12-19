from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from companyiq.config import (
    CompanyIQError, ConfigurationError, DuplicateDocumentError, ProviderError,
    Settings, UsageLimitError,
)
from companyiq.provider import OpenAIProvider
from companyiq.service import CompanyIQService
from conftest import OWNER_A, OWNER_B


def test_complete_ingestion_retrieval_and_grounded_response(service, pdf):
    progress = []
    doc = service.ingest(OWNER_A, "handbook.pdf", pdf, progress=lambda p, message: progress.append(p))
    assert doc["status"] == "ready" and doc["pages"] == 5 and doc["chunks"] >= 5
    assert progress[-1] == 1
    assert progress == sorted(progress)
    answer = service.ask(OWNER_A, "How much annual leave do employees receive?")
    assert answer["supported"] is True
    assert "30 calendar days" in answer["answer"]
    assert answer["sources"][0]["filename"] == "handbook.pdf"
    assert answer["sources"][0]["page"] == 1
    stats = service.dashboard(OWNER_A)
    assert stats["documents"] == 1 and stats["pages"] == 5
    assert stats["chunks"] == doc["chunks"]
    assert stats["questions"] == 1 and stats["answered"] == 1


def test_duplicate_content_is_prevented_even_when_renamed(service, pdf):
    service.ingest(OWNER_A, "first.pdf", pdf)
    with pytest.raises(DuplicateDocumentError):
        service.ingest(OWNER_A, "renamed.pdf", pdf)
    assert len(service.list_documents(OWNER_A)) == 1


def test_same_pdf_is_allowed_for_other_private_session(service, pdf):
    first = service.ingest(OWNER_A, "a.pdf", pdf)
    second = service.ingest(OWNER_B, "b.pdf", pdf)
    assert first["id"] != second["id"]
    assert service.list_documents(OWNER_A)[0]["name"] == "a.pdf"
    assert service.list_documents(OWNER_B)[0]["name"] == "b.pdf"


def test_other_session_cannot_read_query_or_delete_document(service, pdf):
    doc = service.ingest(OWNER_A, "a.pdf", pdf)
    assert service.list_documents(OWNER_B) == []
    assert service.dashboard(OWNER_B)["documents"] == 0
    answer = service.ask(OWNER_B, "annual leave", document_ids=[doc["id"]])
    assert answer["supported"] is False and answer["sources"] == []
    with pytest.raises(CompanyIQError):
        service.delete_document(OWNER_B, doc["id"])
    assert service.list_documents(OWNER_A)[0]["status"] == "ready"


def test_vector_query_is_isolated_even_with_identical_embeddings(service, pdf):
    a = service.ingest(OWNER_A, "a.pdf", pdf)
    b = service.ingest(OWNER_B, "b.pdf", pdf)
    query = service.provider.embed(["annual leave"])[0]
    found = service.vectors.search(
        OWNER_B, service.settings.embedding_model, query,
        [a["id"], b["id"]], 12, 0,
    )
    assert found
    assert all(source.document_id == b["id"] and source.filename == "b.pdf" for source in found)


def test_delete_removes_manifest_and_vectors_but_not_other_session(service, pdf):
    a = service.ingest(OWNER_A, "a.pdf", pdf)
    b = service.ingest(OWNER_B, "b.pdf", pdf)
    service.delete_document(OWNER_A, a["id"])
    assert service.list_documents(OWNER_A) == []
    records = service.vectors.collection(service.settings.embedding_model).get(
        where={"document_id": a["id"]}
    )
    assert records["ids"] == []
    assert service.list_documents(OWNER_B)[0]["id"] == b["id"]


def test_empty_document_selection_does_not_search_all(service, pdf, mock_client):
    service.ingest(OWNER_A, "a.pdf", pdf)
    result = service.ask(OWNER_A, "annual leave", document_ids=[])
    assert not result["supported"]
    mock_client.chat.completions.create.assert_not_called()


def test_unanswerable_question_abstains(service, pdf):
    service.ingest(OWNER_A, "a.pdf", pdf)
    service.provider.generate = MagicMock(return_value={"supported": False, "claims": []})
    result = service.ask(OWNER_A, "What is the CEO's salary?")
    assert not result["supported"]
    assert "sufficient information" in result["answer"]
    assert result["sources"] == []


def test_no_reliable_retrieval_does_not_call_llm(service, pdf):
    service.ingest(OWNER_A, "a.pdf", pdf)
    service.vectors.search = MagicMock(return_value=[])
    service.provider.generate = MagicMock()
    assert not service.ask(OWNER_A, "unknown")["supported"]
    service.provider.generate.assert_not_called()


def test_missing_api_key_does_not_break_preview_or_dashboard(tmp_path, pdf):
    settings = Settings(data_dir=tmp_path / "missing-key", provider="gemini", gemini_api_key="")
    service = CompanyIQService(settings)
    assert not service.configuration()["configured"]
    assert "api_key" not in service.configuration()
    assert service.inspect_pdf("sample.pdf", pdf)["pages"] == 5
    assert service.dashboard(OWNER_A)["documents"] == 0
    with pytest.raises(ConfigurationError, match="GEMINI_API_KEY"):
        service.ingest(OWNER_A, "a.pdf", pdf)
    assert service.list_documents(OWNER_A) == []


def test_failed_ingestion_can_be_retried(service, pdf):
    original = service.provider.embed
    service.provider.embed = MagicMock(side_effect=ProviderError("Provider unavailable."))
    with pytest.raises(ProviderError):
        service.ingest(OWNER_A, "a.pdf", pdf)
    assert service.list_documents(OWNER_A)[0]["status"] == "failed"
    assert service.dashboard(OWNER_A)["documents"] == 0
    service.provider.embed = original
    doc = service.ingest(OWNER_A, "a.pdf", pdf)
    assert doc["status"] == "ready"
    assert len(service.list_documents(OWNER_A)) == 1


def test_chroma_and_manifest_persist_across_service_instances(service, settings, mock_client, pdf):
    first = service.ingest(OWNER_A, "a.pdf", pdf)
    second_service = CompanyIQService(settings, provider=OpenAIProvider(settings, client=mock_client))
    assert second_service.list_documents(OWNER_A)[0]["id"] == first["id"]
    assert second_service.ask(OWNER_A, "annual leave")["sources"][0]["page"] == 1


def test_clear_questions_is_owner_scoped(service):
    service.ask(OWNER_A, "question A")
    service.ask(OWNER_B, "question B")
    service.clear_questions(OWNER_A)
    assert service.dashboard(OWNER_A)["questions"] == 0
    assert service.dashboard(OWNER_B)["questions"] == 1


@pytest.mark.parametrize("owner", ["", "short", "../private", "A" * 64, None])
def test_invalid_session_identifier_rejected(service, owner):
    with pytest.raises(CompanyIQError):
        service.list_documents(owner)


def test_no_raw_pdf_bytes_written_to_storage(service, pdf):
    service.ingest(OWNER_A, "a.pdf", pdf)
    assert not list(service.settings.data_dir.rglob("*.pdf"))


def test_daily_usage_caps_apply_to_a_session_and_the_whole_demo(settings, mock_client):
    settings = replace(
        settings,
        session_daily_question_limit=2,
        global_daily_question_limit=2,
    )
    service = CompanyIQService(
        settings, provider=OpenAIProvider(settings, client=mock_client)
    )
    today = datetime.now(timezone.utc).date().isoformat()
    usage = service.repository.reserve_usage

    usage(OWNER_A, today, "questions", 1, 2, 2)
    usage(OWNER_A, today, "questions", 1, 2, 2)
    with pytest.raises(UsageLimitError, match="session"):
        usage(OWNER_A, today, "questions", 1, 2, 2)
    with pytest.raises(UsageLimitError, match="public-demo"):
        usage(OWNER_B, today, "questions", 1, 2, 2)


def test_question_quota_blocks_provider_calls_before_recording_another_question(
    settings, mock_client, pdf
):
    settings = replace(
        settings,
        session_daily_question_limit=1,
        global_daily_question_limit=1,
    )
    service = CompanyIQService(
        settings, provider=OpenAIProvider(settings, client=mock_client)
    )
    service.ingest(OWNER_A, "a.pdf", pdf)
    first = service.ask(OWNER_A, "How much annual leave?")
    assert first["sources"]
    calls_after_first = mock_client.embeddings.create.call_count

    with pytest.raises(UsageLimitError):
        service.ask(OWNER_A, "What are the working hours?")
    assert mock_client.embeddings.create.call_count == calls_after_first
    assert service.dashboard(OWNER_A)["questions"] == 1


def test_embedding_quota_blocks_provider_before_embedding(settings, mock_client, pdf):
    settings = replace(
        settings,
        session_daily_embedding_chunk_limit=1,
        global_daily_embedding_chunk_limit=1,
    )
    service = CompanyIQService(
        settings, provider=OpenAIProvider(settings, client=mock_client)
    )
    with pytest.raises(UsageLimitError):
        service.ingest(OWNER_A, "a.pdf", pdf)
    mock_client.embeddings.create.assert_not_called()
    assert service.list_documents(OWNER_A)[0]["status"] == "failed"


def test_delete_session_removes_its_documents_activity_and_vectors(service, pdf):
    owner_a_doc = service.ingest(OWNER_A, "a.pdf", pdf)
    service.ask(OWNER_A, "How much annual leave?")
    service.ingest(OWNER_B, "b.pdf", pdf)

    service.delete_session(OWNER_A)

    assert service.list_documents(OWNER_A) == []
    assert service.dashboard(OWNER_A)["questions"] == 0
    assert service.dashboard(OWNER_A)["recent_activity"] == []
    assert service.list_documents(OWNER_B)[0]["name"] == "b.pdf"
    records = service.vectors.collection(service.settings.embedding_model).get(
        where={"document_id": owner_a_doc["id"]}
    )
    assert records["ids"] == []


def test_expired_session_cleanup_removes_local_vectors_and_records(service, pdf):
    document = service.ingest(OWNER_A, "old.pdf", pdf)
    service.touch_session(OWNER_A)
    expired = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
    with service.repository.connection() as db:
        db.execute(
            "UPDATE sessions SET last_seen=? WHERE owner=?",
            (expired, OWNER_A),
        )

    service._sweep_expired_sessions()

    assert service.list_documents(OWNER_A) == []
    records = service.vectors.collection(service.settings.embedding_model).get(
        where={"document_id": document["id"]}
    )
    assert records["ids"] == []

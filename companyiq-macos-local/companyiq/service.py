"""Application orchestration shared by all Streamlit pages."""

import re
import threading
import time
from datetime import datetime, timedelta, timezone

from companyiq.config import CompanyIQError, DocumentError, Settings
from companyiq.documents import chunk_pages, extract_pdf, fingerprint, safe_filename
from companyiq.grounding import INSUFFICIENT, validate_answer
from companyiq.provider import create_provider
from companyiq.repository import Repository
from companyiq.vectors import VectorStore


class CompanyIQService:
    def __init__(self, settings: Settings, provider=None, vectors=None, repository=None):
        self.settings = settings
        self.provider = provider if provider is not None else create_provider(settings)
        self.repository = repository if repository is not None else Repository(settings.data_dir / "manifest.sqlite3")
        self.vectors = vectors if vectors is not None else VectorStore(settings.data_dir / "chroma")
        self.lock = threading.RLock()
        self._last_retention_sweep = 0.0
        self.repository.recover_processing()
        self._sweep_expired_sessions()
        self._last_retention_sweep = time.monotonic()

    @staticmethod
    def validate_owner(owner: str):
        if not isinstance(owner, str) or not re.fullmatch(r"[a-f0-9]{64}", owner):
            raise CompanyIQError("Your private session expired. Reload the application to start a new session.")

    def configuration(self) -> dict:
        return {
            name: getattr(self.settings, name)
            for name in (
                "provider", "provider_name", "api_key_name", "configured", "chat_model", "embedding_model", "max_upload_mb",
                "max_pages", "max_documents", "chunk_size", "chunk_overlap", "top_k", "min_similarity",
                "session_daily_question_limit", "global_daily_question_limit",
                "session_daily_embedding_chunk_limit", "global_daily_embedding_chunk_limit",
                "session_retention_days",
            )
        }

    def _sweep_expired_sessions(self):
        now_utc = datetime.now(timezone.utc)
        cutoff = (now_utc - timedelta(days=self.settings.session_retention_days)).isoformat()
        for expired_owner in self.repository.expired_sessions(cutoff):
            for document in self.repository.list_documents(expired_owner):
                self.vectors.delete_document(
                    expired_owner, document["indexed_model"], document["id"]
                )
            self.repository.delete_session(expired_owner)
        usage_cutoff = (now_utc.date() - timedelta(days=90)).isoformat()
        self.repository.purge_old_usage(usage_cutoff)

    def touch_session(self, owner: str):
        self.validate_owner(owner)
        with self.lock:
            if time.monotonic() - self._last_retention_sweep >= 3600:
                self._sweep_expired_sessions()
                self._last_retention_sweep = time.monotonic()
            self.repository.touch_session(owner)

    def delete_session(self, owner: str):
        self.validate_owner(owner)
        with self.lock:
            try:
                for document in self.repository.list_documents(owner):
                    self.vectors.delete_document(
                        owner, document["indexed_model"], document["id"]
                    )
                self.repository.delete_session(owner)
            except Exception:
                raise CompanyIQError(
                    "Could not remove all data for this session. Please retry."
                ) from None

    def _reserve_usage(self, owner: str, kind: str, amount: int):
        day = datetime.now(timezone.utc).date().isoformat()
        if kind == "questions":
            per_session = self.settings.session_daily_question_limit
            global_limit = self.settings.global_daily_question_limit
        else:
            per_session = self.settings.session_daily_embedding_chunk_limit
            global_limit = self.settings.global_daily_embedding_chunk_limit
        self.repository.reserve_usage(
            owner, day, kind, amount, per_session, global_limit
        )

    def list_documents(self, owner: str) -> list[dict]:
        self.validate_owner(owner)
        return self.repository.list_documents(owner)

    def dashboard(self, owner: str) -> dict:
        self.validate_owner(owner)
        return self.repository.dashboard(owner)

    def inspect_pdf(self, filename: str, data: bytes) -> dict:
        pages = extract_pdf(data, filename, self.settings)
        return {
            "pages": len(pages),
            "text_pages": sum(bool(page.text.strip()) for page in pages),
            "preview": "\n\n".join(
                f"Page {page.number}\n{page.text}" for page in pages if page.text
            )[:1500],
        }

    def ingest(
        self, owner: str, filename: str, data: bytes,
        chunk_size=None, chunk_overlap=None, progress=None,
    ) -> dict:
        self.validate_owner(owner)
        size = self.settings.chunk_size if chunk_size is None else int(chunk_size)
        overlap = self.settings.chunk_overlap if chunk_overlap is None else int(chunk_overlap)
        Settings.validate_chunking(size, overlap)
        self.provider.require_configuration()
        emit = progress or (lambda fraction, message: None)
        name = safe_filename(filename)
        emit(0.05, "Validating PDF and extracting page text")
        pages = extract_pdf(data, name, self.settings)
        with self.lock:
            if sum(doc["status"] == "ready" for doc in self.list_documents(owner)) >= self.settings.max_documents:
                raise DocumentError(f"Your session is limited to {self.settings.max_documents} indexed documents.")
            document_id = self.repository.reserve(
                owner, fingerprint(data), name=name, pages=len(pages),
                size_bytes=len(data), indexed_model=self.settings.embedding_model,
                chunk_size=size, chunk_overlap=overlap,
            )
            try:
                chunks = chunk_pages(pages, document_id, name, size, overlap)
                if not chunks:
                    raise DocumentError("No searchable text chunks were found.")
                if len(chunks) > 1500:
                    raise DocumentError("This PDF generates too many chunks. Use a larger chunk size or split the PDF.")
                emit(0.20, f"Created {len(chunks)} page-aware chunks")
                self._reserve_usage(owner, "embedding_chunks", len(chunks))
                embeddings = self.provider.embed(
                    [chunk.text for chunk in chunks],
                    task_type="RETRIEVAL_DOCUMENT",
                    progress=lambda fraction: emit(
                        0.20 + 0.60 * fraction, f"Generating {self.settings.provider_name} embeddings"
                    ),
                )
                emit(0.85, "Saving vectors to ChromaDB")
                self.vectors.upsert(owner, self.settings.embedding_model, chunks, embeddings)
                self.repository.finish(owner, document_id, len(chunks))
                self.repository.activity(
                    owner, "upload", name, f"{len(pages)} pages · {len(chunks)} chunks indexed"
                )
                emit(1.0, "Document indexed and ready to search")
                return self.repository.get_document(owner, document_id)
            except Exception as exc:
                try:
                    self.vectors.delete_document(owner, self.settings.embedding_model, document_id)
                except Exception:
                    # Failed manifest rows are never included in retrieval, even
                    # if a local-store failure also prevents cleanup.
                    pass
                message = str(exc) if isinstance(exc, CompanyIQError) else (
                    "Document indexing failed. Check local storage availability and retry."
                )
                self.repository.fail(owner, document_id, message)
                self.repository.activity(owner, "error", name, "Indexing failed; safe to retry")
                if isinstance(exc, CompanyIQError):
                    raise
                raise CompanyIQError(message) from None

    def delete_document(self, owner: str, document_id: str):
        self.validate_owner(owner)
        with self.lock:
            document = self.repository.get_document(owner, document_id)
            try:
                self.vectors.delete_document(owner, document["indexed_model"], document_id)
                self.repository.delete(owner, document_id)
            except Exception:
                raise CompanyIQError("Could not remove the indexed document. Please retry.") from None
            self.repository.activity(owner, "delete", document["name"], "Document and its indexed chunks removed")

    def ask(self, owner: str, question: str, history=None, document_ids=None) -> dict:
        self.validate_owner(owner)
        if not isinstance(question, str) or not question.strip():
            raise CompanyIQError("Enter a question about your uploaded documents.")
        question = question.strip()
        if len(question) > 2000:
            raise CompanyIQError("Keep your question under 2,000 characters.")
        started = time.monotonic()
        history = history or []
        question_id = None

        def result(answer=INSUFFICIENT, sources=None, retrieved_count=0):
            sources = sources or []
            if question_id is not None:
                self.repository.answer_question(owner, question_id, bool(sources))
            return {
                "question": question, "answer": answer, "supported": bool(sources),
                "sources": [source.to_dict() for source in sources],
                "retrieved_count": retrieved_count,
                "model": self.settings.chat_model,
                "elapsed_ms": int((time.monotonic() - started) * 1000),
            }

        with self.lock:
            ready = [
                doc for doc in self.list_documents(owner)
                if doc["status"] == "ready" and doc["indexed_model"] == self.settings.embedding_model
            ]
            if document_ids is not None:
                ready = [doc for doc in ready if doc["id"] in document_ids]
            if not ready:
                question_id = self.repository.add_question(owner, question)
                self.repository.activity(owner, "question", "Asked a question", question[:120])
                return result()
            self.provider.require_configuration()
            self._reserve_usage(owner, "questions", 1)
            question_id = self.repository.add_question(owner, question)
            self.repository.activity(owner, "question", "Asked a question", question[:120])
            standalone_question = self.provider.rewrite(question, history)
            embedding = self.provider.embed([standalone_question], task_type="RETRIEVAL_QUERY")[0]
            try:
                sources = self.vectors.search(
                    owner, self.settings.embedding_model, embedding,
                    [doc["id"] for doc in ready], self.settings.top_k, self.settings.min_similarity,
                )
            except Exception:
                raise CompanyIQError("The vector search is unavailable. Please retry or re-index your document.") from None
            if not sources:
                return result()
            payload = self.provider.generate(question, sources, history)
            answer, cited = validate_answer(payload, sources)
            return result(answer, cited, len(sources))

    def clear_questions(self, owner: str):
        self.validate_owner(owner)
        self.repository.clear_questions(owner)

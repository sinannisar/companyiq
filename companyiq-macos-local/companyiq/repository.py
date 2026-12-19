"""Private-session metadata and activity using parameterized SQLite queries.

Chroma persists vectors and extracted chunks; SQLite is a small local manifest,
not a replacement for Chroma. Raw uploaded PDF bytes are never persisted.
"""

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from companyiq.config import DocumentError, DuplicateDocumentError


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Repository:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.lock = threading.RLock()
        with self.connection() as db:
            db.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    owner TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    name TEXT NOT NULL,
                    pages INTEGER NOT NULL,
                    chunks INTEGER NOT NULL DEFAULT 0,
                    size_bytes INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    uploaded_at TEXT NOT NULL,
                    error TEXT,
                    indexed_model TEXT NOT NULL,
                    chunk_size INTEGER NOT NULL,
                    chunk_overlap INTEGER NOT NULL,
                    UNIQUE(owner, fingerprint)
                );
                CREATE TABLE IF NOT EXISTS questions (
                    id TEXT PRIMARY KEY,
                    owner TEXT NOT NULL,
                    question TEXT NOT NULL,
                    supported INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS activity (
                    id TEXT PRIMARY KEY,
                    owner TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    title TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS documents_owner ON documents(owner);
                CREATE INDEX IF NOT EXISTS questions_owner ON questions(owner);
                CREATE INDEX IF NOT EXISTS activity_owner ON activity(owner, created_at);
                """
            )

    @contextmanager
    def connection(self):
        with self.lock:
            db = sqlite3.connect(str(self.path), timeout=30)
            db.row_factory = sqlite3.Row
            try:
                yield db
                db.commit()
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()

    def list_documents(self, owner: str) -> list[dict]:
        with self.connection() as db:
            rows = db.execute(
                """SELECT id,name,pages,chunks,size_bytes,status,uploaded_at,error,
                   indexed_model,chunk_size,chunk_overlap FROM documents
                   WHERE owner=? ORDER BY uploaded_at DESC""", (owner,)
            ).fetchall()
        return [dict(row) for row in rows]

    def get_document(self, owner: str, document_id: str) -> dict:
        with self.connection() as db:
            row = db.execute(
                "SELECT * FROM documents WHERE owner=? AND id=?", (owner, document_id)
            ).fetchone()
        if row is None:
            raise DocumentError("That document is not available in this private session.")
        result = dict(row)
        result.pop("owner")
        result.pop("fingerprint")
        return result

    def reserve(self, owner: str, file_hash: str, **fields) -> str:
        with self.connection() as db:
            existing = db.execute(
                "SELECT id,status FROM documents WHERE owner=? AND fingerprint=?", (owner, file_hash)
            ).fetchone()
            if existing and existing["status"] == "ready":
                raise DuplicateDocumentError("This PDF is already indexed in your session.")
            if existing and existing["status"] == "processing":
                raise DocumentError("This PDF is already processing. Wait for the upload to finish.")
            document_id = existing["id"] if existing else uuid4().hex
            if existing:
                db.execute("DELETE FROM documents WHERE owner=? AND id=?", (owner, document_id))
            db.execute(
                """INSERT INTO documents
                   (id,owner,fingerprint,name,pages,chunks,size_bytes,status,uploaded_at,
                    indexed_model,chunk_size,chunk_overlap)
                   VALUES (?,?,?,?,?,0,?,'processing',?,?,?,?)""",
                (document_id, owner, file_hash, fields["name"], fields["pages"],
                 fields["size_bytes"], now(), fields["indexed_model"],
                 fields["chunk_size"], fields["chunk_overlap"]),
            )
        return document_id

    def finish(self, owner: str, document_id: str, chunks: int):
        with self.connection() as db:
            db.execute(
                "UPDATE documents SET status='ready', chunks=?, error=NULL WHERE owner=? AND id=?",
                (chunks, owner, document_id),
            )

    def fail(self, owner: str, document_id: str, error: str):
        with self.connection() as db:
            db.execute(
                "UPDATE documents SET status='failed', chunks=0, error=? WHERE owner=? AND id=?",
                (error, owner, document_id),
            )

    def delete(self, owner: str, document_id: str):
        with self.connection() as db:
            db.execute("DELETE FROM documents WHERE owner=? AND id=?", (owner, document_id))

    def activity(self, owner: str, kind: str, title: str, detail: str = ""):
        with self.connection() as db:
            db.execute(
                "INSERT INTO activity VALUES (?,?,?,?,?,?)",
                (uuid4().hex, owner, kind, title[:200], detail[:500], now()),
            )

    def add_question(self, owner: str, question: str) -> str:
        question_id = uuid4().hex
        with self.connection() as db:
            db.execute(
                "INSERT INTO questions VALUES (?,?,?,0,?)",
                (question_id, owner, question, now()),
            )
        return question_id

    def answer_question(self, owner: str, question_id: str, supported: bool):
        with self.connection() as db:
            db.execute(
                "UPDATE questions SET supported=? WHERE owner=? AND id=?",
                (int(supported), owner, question_id),
            )

    def dashboard(self, owner: str) -> dict:
        with self.connection() as db:
            totals = db.execute(
                """SELECT count(*) AS documents,coalesce(sum(pages),0) AS pages,
                   coalesce(sum(chunks),0) AS chunks FROM documents WHERE owner=? AND status='ready'""",
                (owner,),
            ).fetchone()
            questions = db.execute(
                """SELECT count(*) AS questions,coalesce(sum(supported),0) AS answered
                   FROM questions WHERE owner=?""", (owner,)
            ).fetchone()
            activity = db.execute(
                """SELECT kind,title,detail,created_at FROM activity WHERE owner=?
                   ORDER BY created_at DESC LIMIT 8""", (owner,)
            ).fetchall()
        return {**dict(totals), **dict(questions), "recent_activity": [dict(row) for row in activity]}

    def clear_questions(self, owner: str):
        with self.connection() as db:
            db.execute("DELETE FROM questions WHERE owner=?", (owner,))
            db.execute("DELETE FROM activity WHERE owner=? AND kind='question'", (owner,))

    def recover_processing(self):
        # One Streamlit server process per local persistent store. After a server
        # restart any old in-flight ingestion is incomplete and safe to retry.
        with self.connection() as db:
            db.execute(
                """UPDATE documents SET status='failed', error='Processing was interrupted. Please retry.',
                   chunks=0 WHERE status='processing'"""
            )

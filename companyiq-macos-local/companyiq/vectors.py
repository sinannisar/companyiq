"""Chroma persistence with an explicit owner filter on every data operation."""

import hashlib
import math
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from companyiq.models import Chunk, Source


class VectorStore:
    def __init__(self, path: Path):
        self.client = chromadb.PersistentClient(
            path=str(path),
            settings=ChromaSettings(anonymized_telemetry=False),
        )

    def collection(self, model: str):
        name = "companyiq_" + hashlib.sha256(model.encode()).hexdigest()[:20]
        return self.client.get_or_create_collection(
            name=name, metadata={"hnsw:space": "cosine"}, embedding_function=None
        )

    @staticmethod
    def scope(owner: str, document_ids: list[str]) -> dict:
        return {"$and": [{"owner": owner}, {"document_id": {"$in": document_ids}}]}

    def upsert(self, owner: str, model: str, chunks: list[Chunk], embeddings: list[list[float]]):
        if len(chunks) != len(embeddings):
            raise ValueError("Embedding count did not match document chunks.")
        collection = self.collection(model)
        for offset in range(0, len(chunks), 64):
            batch = chunks[offset:offset + 64]
            collection.upsert(
                ids=[chunk.id for chunk in batch],
                embeddings=embeddings[offset:offset + 64],
                documents=[chunk.text for chunk in batch],
                metadatas=[
                    {"owner": owner, "document_id": chunk.document_id,
                     "filename": chunk.filename, "page": chunk.page, "position": chunk.position}
                    for chunk in batch
                ],
            )

    def delete_document(self, owner: str, model: str, document_id: str):
        self.collection(model).delete(where=self.scope(owner, [document_id]))

    def search(
        self, owner: str, model: str, embedding: list[float],
        document_ids: list[str], top_k: int, min_similarity: float
    ) -> list[Source]:
        if not document_ids:
            return []
        result = self.collection(model).query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=self.scope(owner, document_ids),
            include=["documents", "metadatas", "distances"],
        )
        sources = []
        for chunk_id, text, metadata, distance in zip(
            result["ids"][0], result["documents"][0],
            result["metadatas"][0], result["distances"][0],
        ):
            # Defense in depth even if a storage filter regresses.
            if metadata["owner"] != owner or metadata["document_id"] not in document_ids:
                continue
            similarity = max(-1.0, min(1.0, 1.0 - float(distance)))
            if not math.isfinite(similarity) or similarity < min_similarity:
                continue
            sources.append(Source(
                id=f"S{len(sources) + 1}", chunk_id=chunk_id,
                document_id=metadata["document_id"], filename=metadata["filename"],
                page=int(metadata["page"]), text=text, similarity=similarity,
            ))
        return sources

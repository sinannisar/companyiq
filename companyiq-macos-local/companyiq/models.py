"""Small typed contracts shared across extraction, indexing and generation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Page:
    number: int
    text: str


@dataclass(frozen=True)
class Chunk:
    id: str
    document_id: str
    filename: str
    page: int
    text: str
    position: int


@dataclass(frozen=True)
class Source:
    id: str
    chunk_id: str
    document_id: str
    filename: str
    page: int
    text: str
    similarity: float

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "filename": self.filename,
            "page": self.page,
            "text": self.text,
            "similarity": round(self.similarity, 4),
        }

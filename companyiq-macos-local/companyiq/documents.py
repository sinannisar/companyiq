"""In-memory PDF validation and page-preserving, paragraph-aware chunking."""

import hashlib
import re

import pymupdf

from companyiq.config import DocumentError, Settings
from companyiq.models import Chunk, Page


def safe_filename(name: str) -> str:
    # A display name, never a filesystem path.
    name = str(name).replace("\\", "/").split("/")[-1]
    name = re.sub(r"[\x00-\x1f\x7f]", "", name).strip()[:180]
    if not name.lower().endswith(".pdf"):
        raise DocumentError("Only PDF files are supported. Choose a file ending in .pdf.")
    return name


def fingerprint(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_pdf(data: bytes, filename: str, settings: Settings) -> list[Page]:
    safe_filename(filename)
    if not isinstance(data, bytes) or not data:
        raise DocumentError("The PDF is empty. Choose a readable PDF file.")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise DocumentError(f"The PDF exceeds the {settings.max_upload_mb} MB upload limit.")
    if not data.startswith(b"%PDF-"):
        raise DocumentError("This file is not a valid PDF, regardless of its filename.")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            if document.needs_pass:
                raise DocumentError("Password-protected PDFs are not supported. Upload an unlocked copy.")
            if len(document) > settings.max_pages:
                raise DocumentError(f"Upload PDFs with no more than {settings.max_pages} pages.")
            pages = [
                Page(number=index + 1, text=page.get_text("text", sort=True).strip())
                for index, page in enumerate(document)
            ]
    except DocumentError:
        raise
    except Exception:
        raise DocumentError("The PDF could not be opened. It may be corrupt or unsupported.") from None
    if not pages or not any(page.text for page in pages):
        raise DocumentError(
            "No selectable text was found. Scanned/image-only PDFs need OCR before uploading."
        )
    if sum(len(page.text) for page in pages) > 1_200_000:
        raise DocumentError("The PDF contains too much text. Split it into smaller documents.")
    return pages


def chunk_pages(
    pages: list[Page],
    document_id: str,
    filename: str,
    chunk_size: int = 1200,
    chunk_overlap: int = 180,
) -> list[Chunk]:
    """Split inside each physical PDF page, never mix page numbers.

    Sizes are characters, not tokens. Prefer paragraph/sentence/word boundaries
    in the latter half of a window. Overlap is at most the configured character
    count and the loop always advances, including long unbroken text.
    """
    Settings.validate_chunking(chunk_size, chunk_overlap)
    chunks = []
    for page in pages:
        text = page.text.replace("\x00", "").strip()
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                lower = start + chunk_size // 2
                for delimiter in ("\n\n", ". ", "\n", " "):
                    boundary = text.rfind(delimiter, lower, end)
                    if boundary != -1:
                        end = boundary + len(delimiter)
                        break
            value = text[start:end].strip()
            if value:
                position = len(chunks)
                chunks.append(
                    Chunk(
                        id=f"{document_id}_{position}",
                        document_id=document_id,
                        filename=filename,
                        page=page.number,
                        text=value,
                        position=position,
                    )
                )
            if end >= len(text):
                break
            start = max(start + 1, end - chunk_overlap)
    return chunks

from dataclasses import replace

import pymupdf
import pytest

from companyiq.config import DocumentError, Settings
from companyiq.documents import chunk_pages, extract_pdf, safe_filename
from companyiq.models import Page


def test_extracts_real_pdf_and_physical_page_numbers(pdf, settings):
    pages = extract_pdf(pdf, "handbook.pdf", settings)
    assert len(pages) == 5
    assert [page.number for page in pages] == [1, 2, 3, 4, 5]
    assert "30 calendar days" in pages[0].text
    assert "9 AM to 6 PM" in pages[1].text
    assert all("FICTIONAL SAMPLE DATA" in page.text for page in pages)
    assert all(f"Page {page.number} of 5" in page.text for page in pages)


def test_chunking_preserves_metadata_and_never_crosses_pages():
    pages = [Page(1, ("Alpha sentence. " * 90)), Page(4, ("Beta sentence. " * 90))]
    chunks = chunk_pages(pages, "doc1", "Handbook.pdf", 500, 80)
    assert len(chunks) > 2
    assert len({chunk.id for chunk in chunks}) == len(chunks)
    assert all(chunk.document_id == "doc1" and chunk.filename == "Handbook.pdf" for chunk in chunks)
    assert {chunk.page for chunk in chunks} == {1, 4}
    assert all(len(chunk.text) <= 500 for chunk in chunks)
    assert all(not ("Alpha" in chunk.text and "Beta" in chunk.text) for chunk in chunks)


def test_chunking_long_word_terminates_and_preserves_coverage():
    text = "".join(str(index % 10) for index in range(5000))
    chunks = chunk_pages([Page(7, text)], "d", "a.pdf", 600, 100)
    reconstructed = chunks[0].text + "".join(chunk.text[100:] for chunk in chunks[1:])
    assert reconstructed == text
    assert all(chunk.page == 7 for chunk in chunks)


def test_overlap_is_real():
    chunks = chunk_pages([Page(1, "a" * 1200)], "d", "a.pdf", 500, 80)
    assert chunks[0].text[-80:] == chunks[1].text[:80]


def test_empty_pages_do_not_change_page_numbers():
    chunks = chunk_pages([Page(1, ""), Page(2, "This is the source text.")], "d", "a.pdf")
    assert len(chunks) == 1
    assert chunks[0].page == 2


@pytest.mark.parametrize("data,name", [
    (b"", "a.pdf"), (b"not a PDF", "a.pdf"), (b"%PDF-1.7\ncorrupt", "a.pdf"),
    (b"%PDF-", "a.txt"),
])
def test_invalid_uploads_fail_safely(data, name, settings):
    with pytest.raises(DocumentError):
        extract_pdf(data, name, settings)


def test_file_size_limit_before_parsing(pdf, settings):
    with pytest.raises(DocumentError, match="upload limit"):
        extract_pdf(pdf, "a.pdf", replace(settings, max_upload_mb=0))


def test_page_limit(pdf, settings):
    with pytest.raises(DocumentError, match="pages"):
        extract_pdf(pdf, "a.pdf", replace(settings, max_pages=2))


def test_image_only_pdf_is_explicitly_rejected(settings):
    with pymupdf.open() as doc:
        doc.new_page()
        data = doc.tobytes()
    with pytest.raises(DocumentError, match="OCR"):
        extract_pdf(data, "scan.pdf", settings)


def test_encrypted_pdf_rejected(pdf, settings):
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="reader")
    with pytest.raises(DocumentError, match="Password-protected"):
        extract_pdf(data, "a.pdf", settings)


@pytest.mark.parametrize("size,overlap", [(0, 0), (300, 150), (1000, -1), (3001, 100)])
def test_invalid_chunk_configuration(size, overlap):
    with pytest.raises(DocumentError):
        Settings.validate_chunking(size, overlap)


def test_filename_never_becomes_a_path():
    assert safe_filename("../../private.pdf") == "private.pdf"
    assert safe_filename(r"C:\Users\name\private.pdf") == "private.pdf"

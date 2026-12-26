"""Deterministic guards around resume extraction: files, redaction, evidence."""
from __future__ import annotations

import io
import zipfile

import fitz
import pytest
from docx import Document

from shared.resume_intelligence import documents
from shared.resume_intelligence.documents import DOCX, PDF, TXT, DocumentRejected, read_document
from shared.resume_intelligence.evidence import ExtractorOutput, check_claims, redact_contacts

SOURCE = "Backend Engineer, Example SARL, 2019 - 2023\nBuilt APIs with Python and\nReact.js at Google.\nFrench (fluent)"


def _pdf(text: str = "", pages: int = 1, **save) -> bytes:
    doc = fitz.open()
    for _ in range(pages):
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    return doc.tobytes(**save)


def _docx() -> bytes:
    doc = Document()
    doc.add_paragraph("Profile: engineer with production experience in payments")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Python"
    table.rows[0].cells[1].text = "PostgreSQL"
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def _check(**claim):
    base = {"kind": "skill", "label": "Python", "organization": None, "period": None, "quote": "Built APIs with Python"}
    return check_claims(ExtractorOutput.model_validate({"claims": [{**base, **claim}]}), SOURCE)[0]


def test_reads_pdf_docx_and_text():
    pdf = read_document(_pdf("Python engineer with five years of API work in payments"), "cv.pdf")
    assert pdf.content_type == PDF
    assert pdf.has_text
    docx = read_document(_docx(), "cv.docx")
    assert docx.content_type == DOCX
    assert "Python | PostgreSQL" in docx.text
    assert read_document("Développeuse à Antananarivo".encode(), "cv.txt").content_type == TXT


def test_a_scan_opens_but_is_reported_as_having_no_text():
    assert not read_document(_pdf(), "scan.pdf").has_text


@pytest.mark.parametrize(
    ("content", "name", "code"),
    [
        (b"", "cv.pdf", "empty_file"),
        (b"MZ\x90\x00", "cv.pdf", "unsupported_type"),  # an executable renamed to .pdf
        (b"\x00\x01", "cv.txt", "unsupported_type"),
        (b"PK\x03\x04broken", "cv.docx", "corrupt_file"),
        (b"%PDF-1.7 broken", "cv.pdf", "corrupt_file"),
        (b"x" * (documents.MAX_TEXT_CHARS + 1), "cv.txt", "too_much_text"),
        (b"%PDF-" + b"0" * documents.MAX_FILE_BYTES, "cv.pdf", "too_large"),
    ],
    ids=["empty", "renamed-exe", "binary-txt", "bad-docx", "bad-pdf", "long-text", "too-large"],
)
def test_bad_files_are_refused_with_a_reason(content, name, code):
    with pytest.raises(DocumentRejected) as caught:
        read_document(content, name)
    assert caught.value.code == code


def test_locked_and_oversized_documents_are_refused():
    locked = _pdf("secret", encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw="o", user_pw="u")
    with pytest.raises(DocumentRejected, match="password"):
        read_document(locked, "cv.pdf")
    with pytest.raises(DocumentRejected, match="pages"):
        read_document(_pdf(pages=documents.MAX_PAGES + 1), "cv.pdf")


def test_a_zip_bomb_is_refused_before_it_is_parsed(monkeypatch):
    monkeypatch.setattr(documents, "MAX_DOCX_UNPACKED_BYTES", 1000)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", "0" * 5000)
    with pytest.raises(DocumentRejected, match="unpacked"):
        read_document(buffer.getvalue(), "cv.docx")


def test_contacts_are_removed_and_dates_are_kept():
    text = redact_contacts("a.b+c@mail.example.com | +261 34 12 345 67 | (555) 123-4567 | https://x.example/me | 2019 - 2023")
    assert text == "[email] | [phone] | [phone] | [link] | 2019 - 2023"


@pytest.mark.parametrize(
    ("claim", "expected"),
    [
        ({}, "quoted"),
        ({"quote": "BUILT  APIs\nwith python"}, "quoted"),  # case and line breaks
        ({"label": "React", "quote": "Python and React.js"}, "quoted"),  # known alias
        ({"label": "Kubernetes"}, "inferred"),  # real quote, but it does not say that
        ({"label": "Go", "quote": "React.js at Google"}, "inferred"),  # part of a word
        ({"label": "Rust", "quote": "Expert in Rust"}, "unsupported"),  # invented quote
        ({"kind": "experience", "label": "Backend Engineer", "organization": "Example SARL", "period": "2019 - 2023", "quote": "Backend Engineer, Example SARL"}, "quoted"),
        ({"kind": "experience", "label": "Backend Engineer", "organization": "NASA", "quote": "Backend Engineer"}, "inferred"),
    ],
)
def test_claims_are_graded_against_the_document(claim, expected):
    assert _check(**claim).evidence_status.value == expected


def test_duplicates_are_collapsed_and_skills_normalized():
    claim = {"kind": "skill", "label": "React.js", "organization": None, "period": None, "quote": "React.js"}
    checked = check_claims(ExtractorOutput.model_validate({"claims": [claim, {**claim, "label": "react.JS"}]}), SOURCE)
    assert [c.normalized_skill for c in checked] == ["react"]


def test_output_with_a_hiring_verdict_is_refused():
    with pytest.raises(ValueError, match="recommendation"):
        ExtractorOutput.model_validate({"claims": [], "recommendation": "hire"})

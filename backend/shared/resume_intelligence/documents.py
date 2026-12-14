"""Turn an untrusted upload into text, or say exactly why that is impossible."""
from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PAGES = 30
MAX_TEXT_CHARS = 60_000
MAX_DOCX_UNPACKED_BYTES = 50 * 1024 * 1024
MIN_TEXT_CHARS = 40  # below this a "resume" is a scan or an empty page

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TXT = "text/plain"


class DocumentRejected(ValueError):
    def __init__(self, code: str, message: str, status: int = 422) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass(frozen=True)
class ReadDocument:
    content_type: str
    text: str

    @property
    def has_text(self) -> bool:
        return len(self.text) >= MIN_TEXT_CHARS


def detect_type(content: bytes, filename: str) -> str:
    """Decide from the bytes. The declared type and extension are only claims."""
    if content.startswith(b"%PDF-"):
        return PDF
    if content.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                if "word/document.xml" in archive.namelist():
                    return DOCX
        except zipfile.BadZipFile as exc:
            raise DocumentRejected("corrupt_file", "The file is damaged and cannot be opened.") from exc
    elif filename.lower().endswith((".txt", ".md")) and b"\x00" not in content:
        return TXT
    raise DocumentRejected("unsupported_type", "Upload a PDF, a DOCX or a plain text file.", status=415)


def _read_pdf(content: bytes) -> str:
    import fitz  # PyMuPDF

    try:
        with fitz.open(stream=content, filetype="pdf") as doc:
            if doc.needs_pass:
                raise DocumentRejected("encrypted_file", "The PDF is password protected. Remove the password and try again.")
            if doc.page_count > MAX_PAGES:
                raise DocumentRejected("too_many_pages", f"The document has more than {MAX_PAGES} pages.")
            return "\n".join(page.get_text("text") for page in doc)
    except DocumentRejected:
        raise
    except Exception as exc:
        raise DocumentRejected("corrupt_file", "The PDF is damaged and cannot be read.") from exc


def _read_docx(content: bytes) -> str:
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        if sum(info.file_size for info in archive.infolist()) > MAX_DOCX_UNPACKED_BYTES:
            raise DocumentRejected("too_large", "The document is too large once unpacked.", status=413)
    try:
        lines: list[str] = []
        for block in Document(io.BytesIO(content)).iter_inner_content():
            if isinstance(block, Paragraph):
                lines.append(block.text)
            elif isinstance(block, Table):
                for row in block.rows:
                    # Merged cells repeat; keep each cell once, in order.
                    lines.append(" | ".join(dict.fromkeys(c.text.strip() for c in row.cells if c.text.strip())))
        return "\n".join(lines)
    except Exception as exc:
        raise DocumentRejected("corrupt_file", "The DOCX is damaged and cannot be read.") from exc


def _clean(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def read_document(content: bytes, filename: str) -> ReadDocument:
    if not content:
        raise DocumentRejected("empty_file", "The file is empty.", status=400)
    if len(content) > MAX_FILE_BYTES:
        raise DocumentRejected("too_large", f"The file is larger than {MAX_FILE_BYTES // 1024 // 1024} MB.", status=413)
    content_type = detect_type(content, filename)
    if content_type == PDF:
        raw = _read_pdf(content)
    elif content_type == DOCX:
        raw = _read_docx(content)
    else:
        raw = content.decode("utf-8", errors="replace")
    text = _clean(raw)
    if len(text) > MAX_TEXT_CHARS:
        # Cutting it silently would drop experience without telling anyone.
        raise DocumentRejected("too_much_text", "The document has too much text for a resume. Upload a shorter version.")
    return ReadDocument(content_type=content_type, text=text)

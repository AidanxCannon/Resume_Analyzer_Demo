from __future__ import annotations

from io import BytesIO
from typing import Optional, Tuple

try:
    import fitz
except ImportError:
    fitz = None

import docx
from PyPDF2 import PdfReader

from services.resume_pipeline import build_structured_resume, compose_resume_text, parse_resume_text


def _extract_pdf_text(file_bytes: bytes) -> str:
    if fitz:
        document = fitz.open(stream=file_bytes, filetype="pdf")
        pages = [page.get_text("text") or "" for page in document]
        return "\n".join([page.strip() for page in pages if page.strip()])
    reader = PdfReader(BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join([page.strip() for page in pages if page.strip()])


def _extract_docx_text(file_bytes: bytes) -> str:
    document = docx.Document(BytesIO(file_bytes))
    return "\n".join([paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()])


def extract_resume_content(file_bytes: bytes, file_type: str) -> Tuple[str, "ResumeStructuredData"]:
    file_type = (file_type or "").lower()
    if file_type == "pdf":
        text = _extract_pdf_text(file_bytes)
    elif file_type == "docx":
        text = _extract_docx_text(file_bytes)
    else:
        text = file_bytes.decode("utf-8", errors="ignore")
    parsed = parse_resume_text(raw=text)
    structured = parsed.structured_resume or build_structured_resume(parsed)
    return text, structured

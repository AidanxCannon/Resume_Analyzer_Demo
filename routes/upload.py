from __future__ import annotations

from io import BytesIO

import docx
try:
    import fitz
except ImportError:
    fitz = None
from flask import Blueprint, current_app, g, jsonify, request
from PyPDF2 import PdfReader
from werkzeug.utils import secure_filename

from utils.auth import jwt_required
from services.resume_storage import store_resume_text

upload_bp = Blueprint("upload", __name__, url_prefix="/upload")

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _extract_pdf_text(file_bytes: bytes) -> str:
    if fitz:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        pages = []
        for page in doc:
            text = page.get_text("text") or ""
            if text.strip():
                pages.append(text.strip())
        return "\n".join(pages)
    reader = PdfReader(BytesIO(file_bytes))
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text.strip())
    return "\n".join(pages)


def _extract_docx_text(file_bytes: bytes) -> str:
    document = docx.Document(BytesIO(file_bytes))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


@upload_bp.route("", methods=["POST"])
@jwt_required
def upload_resume():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if not file or file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type"}), 400

    filename = secure_filename(file.filename)
    ext = filename.rsplit(".", 1)[1].lower()
    user_id = g.get("current_user_id")
    if not user_id:
        return jsonify({"error": "Unable to map resume to user"}), 403

    try:
        file_bytes = file.read()
        if not file_bytes:
            return jsonify({"error": "Empty file"}), 400

        if ext == "pdf":
            text = _extract_pdf_text(file_bytes)
        elif ext == "docx":
            text = _extract_docx_text(file_bytes)
        else:
            text = file_bytes.decode("utf-8", errors="ignore")

        cleaned = text.strip()
        if not cleaned:
            return jsonify({"error": "Could not extract text from file"}), 400

        store_resume_text(user_id, cleaned)
        current_app.logger.debug("DEBUG: Resume text snippet: %s", cleaned[:500])
        return jsonify({"message": "Resume uploaded successfully.", "text": cleaned}), 200
    except Exception as exc:  # pylint: disable=broad-except
        return jsonify({"error": str(exc)}), 500

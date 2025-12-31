from datetime import datetime, timezone
from typing import Optional

from flask import Blueprint, current_app, g, jsonify, request
from pymongo.errors import PyMongoError

from models.requests import ResumeJobRequest
from services.exceptions import ServiceError
from services.openai_service import analyze_resume as analyze_resume_service
from services.mongo import get_collection
from services.critique_service import store_critique
from services.resume_pipeline import (
    compose_resume_text,
    decode_uploaded_resume,
    extract_text_from_file_bytes,
)
from services.resume_storage import get_resume_text, store_resume_text
from utils.auth import jwt_required

analyze_bp = Blueprint("analyze", __name__, url_prefix="/analyze")


@analyze_bp.route("", methods=["POST"])
@jwt_required
def analyze_resume_route():
    incoming_payload = request.get_json(silent=True) or {}
    resume_text_value = (
        incoming_payload.get("resume_text")
        or incoming_payload.get("resumeText")
        or ""
    )
    resume_file_base64 = (
        incoming_payload.get("resume_file_base64")
        or incoming_payload.get("resumeFileBase64")
    )
    resume_file_name = (
        incoming_payload.get("resume_file_name")
        or incoming_payload.get("resumeFileName")
    )
    resume_file_bytes: Optional[bytes] = None
    resume_file_type: Optional[str] = None
    if resume_file_base64:
        resume_file_bytes, resume_file_type = decode_uploaded_resume(
            resume_file_base64,
            resume_file_name,
        )
    uploaded_text = (
        extract_text_from_file_bytes(resume_file_bytes, resume_file_type)
        if resume_file_bytes
        else None
    )
    user_id = g.get("current_user_id")
    stored_text = get_resume_text(user_id) if user_id else None
    combined_resume_text = compose_resume_text(
        resume_text_value or stored_text or "",
        uploaded_text,
    )
    validation_payload = dict(incoming_payload)
    validation_payload["resume_text"] = combined_resume_text
    data, errors = ResumeJobRequest.from_dict(validation_payload)
    if errors:
        return jsonify({"error": {"code": 400, "message": errors}}), 400

    data.resume_text = combined_resume_text
    if user_id and combined_resume_text.strip():
        store_resume_text(user_id, combined_resume_text)
        current_app.logger.debug("DEBUG: Resume text snippet: %s", combined_resume_text[:500])

    job_title = None
    preview_html = None
    if isinstance(incoming_payload, dict):
        job_title = incoming_payload.get("job_title") or incoming_payload.get("jobTitle")
        if isinstance(job_title, str):
            job_title = job_title.strip() or None
        preview_html = incoming_payload.get("preview_html") or incoming_payload.get("previewHTML")

    try:
        report = analyze_resume_service(
            resume_text=data.resume_text,
            job_description=data.job_description,
        )
        response_payload = dict(report)
        if job_title:
            response_payload["job_title"] = job_title
            response_payload["jobTitle"] = job_title

        user_id = g.get("current_user_id")
        collection = get_collection("resumes")
        stored_resume_id = None
        if collection is not None and user_id is not None:
            current_time = datetime.now(timezone.utc)
            document = {
                "user_id": str(user_id),
                "job_title": job_title,
                "resume_text": data.resume_text,
                "job_description": data.job_description,
                "analysis_result": report,
                "preview_html": preview_html,
                "created_at": current_time,
            }
            try:
                inserted = collection.insert_one(document)
                stored_resume_id = str(inserted.inserted_id)
                response_payload["resume_id"] = stored_resume_id
                response_payload["resumeId"] = stored_resume_id
                response_payload["created_at"] = current_time.isoformat()
                response_payload["createdAt"] = current_time.isoformat()
            except PyMongoError as mongo_exc:
                current_app.logger.error(
                    "Failed to persist resume analysis for user %s: %s",
                    user_id,
                    mongo_exc,
                )

            try:
                critique_id = store_critique(
                    str(user_id),
                    report,
                    job_title=job_title,
                    resume_text=data.resume_text,
                    job_description=data.job_description,
                    resume_id=stored_resume_id,
                )
                if critique_id:
                    response_payload["critique_id"] = critique_id
                    response_payload["critiqueId"] = critique_id
            except Exception:  # pragma: no cover
                current_app.logger.warning("Unable to store critique for user %s", user_id)

        return jsonify(response_payload), 200
    except ServiceError as exc:
        return (
            jsonify(
                {
                    "error": {
                        "code": 502,
                        "message": str(exc),
                    }
                }
            ),
            502,
        )

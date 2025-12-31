from typing import Optional

from flask import Blueprint, current_app, g, jsonify, request

from services.critique_service import (
    delete_critique,
    get_critique,
    list_critiques,
    update_critique_analysis,
    update_critique_title,
)
from services.exceptions import ServiceError
from services.openai_service import analyze_resume as analyze_resume_service
from utils.auth import jwt_required
from services.resume_pipeline import (
    compose_resume_text,
    decode_uploaded_resume,
    extract_text_from_file_bytes,
)
from services.resume_storage import (
    get_resume_text,
    store_resume_text,
)

critiques_bp = Blueprint("critiques", __name__, url_prefix="/critiques")


def _serialize_critique(doc):
    if not doc:
        return None
    payload = doc.get("payload") or {}
    created_at = doc.get("created_at")
    updated_at = doc.get("updated_at")
    job_title = doc.get("custom_title") or doc.get("job_title") or payload.get("job_title") or payload.get("jobTitle")
    match_score = doc.get("match_score") or payload.get("match_score") or payload.get("matchScore")
    missing_keywords = doc.get("missing_keywords") or payload.get("missing_keywords") or []
    recommendations = doc.get("recommendations") or payload.get("recommendations") or []
    summary = doc.get("summary") or payload.get("summary")

    response = {
        "id": str(doc.get("_id") or doc.get("id")),
        "createdAt": created_at.isoformat() if hasattr(created_at, "isoformat") else created_at,
        "updatedAt": updated_at.isoformat() if hasattr(updated_at, "isoformat") else updated_at,
        "jobTitle": job_title,
        "matchScore": match_score,
        "summary": summary,
        "missingKeywords": missing_keywords,
        "recommendations": recommendations,
        "analysis": payload,
        "jobDescription": doc.get("job_description"),
        "resumeText": doc.get("resume_text"),
        "resumeId": doc.get("resume_id"),
    }
    return response


@critiques_bp.get("")
@jwt_required
def get_critiques():
    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"items": []}), 200
    items = list_critiques(str(user_id))
    return jsonify({"items": items}), 200


@critiques_bp.get("/<critique_id>")
@jwt_required
def get_single_critique(critique_id: str):
    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"error": {"code": 401, "message": "Unauthorized"}}), 401

    document = get_critique(str(user_id), critique_id)
    if not document:
        return jsonify({"error": {"code": 404, "message": "Critique not found"}}), 404

    serialized = _serialize_critique(document)
    return jsonify({"critique": serialized}), 200


@critiques_bp.delete("/<critique_id>")
@jwt_required
def delete_critique_route(critique_id: str):
    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"error": {"code": 401, "message": "Unauthorized"}}), 401
    success = delete_critique(str(user_id), critique_id)
    if not success:
        return jsonify({"error": {"code": 404, "message": "Critique not found"}}), 404
    return jsonify({"status": "deleted"}), 200


@critiques_bp.patch("/<critique_id>")
@jwt_required
def rename_critique_route(critique_id: str):
    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"error": {"code": 401, "message": "Unauthorized"}}), 401

    payload = request.get_json(silent=True) or {}
    title = (
        payload.get("job_title")
        or payload.get("jobTitle")
        or payload.get("title")
        or payload.get("name")
    )
    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": {"code": 400, "message": "A non-empty title is required."}}), 400
    sanitized_title = title.strip()
    updated = update_critique_title(str(user_id), critique_id, sanitized_title)
    if not updated:
        return jsonify({"error": {"code": 404, "message": "Critique not found"}}), 404
    serialized = _serialize_critique(updated)
    return jsonify({"critique": serialized}), 200


@critiques_bp.post("/<critique_id>/reanalyze")
@jwt_required
def reanalyze_critique_route(critique_id: str):
    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"error": {"code": 401, "message": "Unauthorized"}}), 401

    document = get_critique(str(user_id), critique_id)
    if not document:
        return jsonify({"error": {"code": 404, "message": "Critique not found"}}), 404

    stored_payload = document.get("payload") or {}
    stored_resume_text = document.get("resume_text") or stored_payload.get("resume_text")
    stored_job_description = document.get("job_description") or stored_payload.get("job_description")
    job_title = (
        document.get("job_title")
        or stored_payload.get("job_title")
        or stored_payload.get("jobTitle")
    )
    request_body = request.get_json(silent=True) or {}
    user_id = g.get("current_user_id")
    if not stored_resume_text and user_id:
        stored_resume_text = get_resume_text(user_id)
    override_resume_text = (
        request_body.get("resume_text") or request_body.get("resumeText")
    )
    resume_file_base64 = (
        request_body.get("resume_file_base64") or request_body.get("resumeFileBase64")
    )
    resume_file_name = (
        request_body.get("resume_file_name") or request_body.get("resumeFileName")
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
    final_resume_text = compose_resume_text(
        override_resume_text or stored_resume_text or "",
        uploaded_text,
    )
    override_job_description = (
        request_body.get("job_description") or request_body.get("jobDescription")
    )
    final_job_description = override_job_description or stored_job_description

    if not final_resume_text or not final_job_description:
        return (
            jsonify(
                {
                    "error": {
                        "code": 422,
                        "message": "Critique does not contain sufficient data to re-run analysis.",
                    }
                }
            ),
            422,
        )

    try:
        report = analyze_resume_service(
            resume_text=final_resume_text,
            job_description=final_job_description,
        )
    except ServiceError as exc:
        current_app.logger.error("Reanalyze failed for critique %s: %s", critique_id, exc)
        return jsonify({"error": {"code": 502, "message": str(exc)}}), 502

    if user_id and final_resume_text.strip():
        store_resume_text(user_id, final_resume_text)
        current_app.logger.debug("DEBUG: Resume text snippet: %s", final_resume_text[:500])
    updated = update_critique_analysis(
        str(user_id),
        critique_id,
        report,
        resume_text=final_resume_text,
        job_description=final_job_description,
    )
    if not updated:
        return jsonify({"error": {"code": 500, "message": "Failed to update critique."}}), 500

    refreshed = get_critique(str(user_id), critique_id)
    serialized = _serialize_critique(refreshed)
    return jsonify({"critique": serialized}), 200

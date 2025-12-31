from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, jsonify
from pymongo import DESCENDING
from pymongo.errors import PyMongoError

from services.mongo import get_collection
from utils.auth import jwt_required

previews_bp = Blueprint("previews", __name__, url_prefix="/previews")


def _serialize_preview(document: dict) -> dict:
    created_at = document.get("created_at")
    if isinstance(created_at, datetime):
        created_at_iso = created_at.isoformat()
    else:
        created_at_iso = created_at

    analysis = document.get("analysis_result")

    return {
        "id": str(document.get("_id")),
        "jobTitle": document.get("job_title"),
        "analysisResult": analysis,
        "previewHTML": document.get("preview_html"),
        "generatedResumeText": document.get("generated_resume_text"),
        "generatedZipBase64": document.get("generated_zip_base64"),
        "generatedPdfBase64": document.get("generated_pdf_base64"),
        "generatedDocxBase64": document.get("generated_docx_base64"),
        "resumeText": document.get("resume_text"),
        "jobDescription": document.get("job_description"),
        "createdAt": created_at_iso,
    }


@previews_bp.get("")
@jwt_required
def list_previews():
    collection = get_collection("resumes")
    if collection is None:
        return jsonify({"items": []}), 200

    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"items": []}), 200

    try:
        documents = list(
            collection.find({"user_id": str(user_id)}).sort("created_at", DESCENDING)
        )
    except PyMongoError as exc:
        current_app.logger.error("Failed to fetch resume previews: %s", exc)
        return jsonify({"error": "Unable to fetch resume previews"}), 500

    return jsonify({"items": [_serialize_preview(doc) for doc in documents]}), 200


@previews_bp.delete("")
@jwt_required
def clear_previews():
    """Delete all saved previews/analyses for the authenticated user."""
    collection = get_collection("resumes")
    if collection is None:
        return jsonify({"deleted": 0}), 200

    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"deleted": 0}), 200

    try:
        result = collection.delete_many({"user_id": str(user_id)})
        return jsonify({"deleted": int(result.deleted_count)}), 200
    except PyMongoError as exc:
        current_app.logger.error("Failed to clear previews: %s", exc)
        return jsonify({"error": "Unable to clear previews"}), 500


@previews_bp.post("/clear")
@jwt_required
def clear_previews_post():
    """Alternate clear endpoint using POST to avoid proxies disallowing DELETE."""
    return clear_previews()


@previews_bp.get("/<string:resume_id>")
@jwt_required
def get_preview(resume_id: str):
    collection = get_collection("resumes")
    if collection is None:
        return jsonify({"success": False, "message": "Resume not found"}), 200

    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"success": False, "message": "Resume not found"}), 200

    try:
        object_id = ObjectId(resume_id)
    except (InvalidId, TypeError):
        return jsonify({"success": False, "message": "Invalid resume identifier"}), 200

    try:
        document = collection.find_one(
            {"_id": object_id, "user_id": str(user_id)}
        )
    except PyMongoError as exc:
        current_app.logger.error("Failed to load resume preview %s: %s", resume_id, exc)
        return jsonify({"error": "Unable to load resume preview"}), 500

    if document is None:
        return jsonify({"success": False, "message": "Resume not found"}), 200

    preview_data = _serialize_preview(document)
    preview_data["success"] = True
    return jsonify(preview_data), 200

@previews_bp.patch("/<string:resume_id>")
@jwt_required
def rename_preview(resume_id: str):
    collection = get_collection("resumes")
    if collection is None:
        return jsonify({"error": "DB unavailable"}), 503

    user_id = g.get("current_user_id")
    if user_id is None:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        object_id = ObjectId(resume_id)
    except (InvalidId, TypeError):
        return jsonify({"error": "Invalid id"}), 400

    from flask import request
    payload = request.get_json(silent=True) or {}
    new_title = payload.get("jobTitle") or payload.get("job_title")
    if not isinstance(new_title, str) or not new_title.strip():
        return jsonify({"error": "jobTitle is required"}), 400

    try:
        result = collection.update_one(
            {"_id": object_id, "user_id": str(user_id)},
            {"$set": {"job_title": new_title.strip()}},
        )
        if not result.matched_count:
            return jsonify({"error": "Not found"}), 404
        return jsonify({"success": True}), 200
    except PyMongoError as exc:
        current_app.logger.error("Rename failed: %s", exc)
        return jsonify({"error": "Unable to rename"}), 500


@previews_bp.delete("/<string:resume_id>")
@jwt_required
def delete_preview(resume_id: str):
    collection = get_collection("resumes")
    if collection is None:
        return jsonify({"error": "DB unavailable"}), 503
    user_id = g.get("current_user_id")
    try:
        object_id = ObjectId(resume_id)
    except (InvalidId, TypeError):
        return jsonify({"error": "Invalid id"}), 400
    try:
        result = collection.delete_one({"_id": object_id, "user_id": str(user_id)})
        if not result.deleted_count:
            return jsonify({"error": "Not found"}), 404
        return jsonify({"success": True}), 200
    except PyMongoError as exc:
        current_app.logger.error("Delete failed: %s", exc)
        return jsonify({"error": "Unable to delete"}), 500

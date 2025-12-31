from flask import Blueprint, jsonify, request

from models.requests import ResumeOnlyRequest
from services.exceptions import ServiceError
from services.openai_service import summarize_resume as summarize_resume_service
from utils.auth import jwt_required

summary_bp = Blueprint("summary", __name__, url_prefix="/summary")


@summary_bp.route("", methods=["POST"])
@jwt_required
def summarize_resume_route():
    payload = request.get_json(silent=True)
    data, errors = ResumeOnlyRequest.from_dict(payload)
    if errors:
        return jsonify({"error": {"code": 400, "message": errors}}), 400

    try:
        summary = summarize_resume_service(resume_text=data.resume_text)
        return jsonify(summary), 200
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

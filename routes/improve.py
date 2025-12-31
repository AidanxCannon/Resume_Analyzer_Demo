from flask import Blueprint, jsonify, request

from models.requests import ResumeJobRequest
from services.exceptions import ServiceError
from services.openai_service import improve_resume as improve_resume_service
from utils.auth import jwt_required

improve_bp = Blueprint("improve", __name__, url_prefix="/improve")


@improve_bp.route("", methods=["POST"])
@jwt_required
def improve_resume_route():
    payload = request.get_json(silent=True)
    data, errors = ResumeJobRequest.from_dict(payload)
    if errors:
        return jsonify({"error": {"code": 400, "message": errors}}), 400

    try:
        improved = improve_resume_service(
            resume_text=data.resume_text,
            job_description=data.job_description,
        )
        return jsonify(improved), 200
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

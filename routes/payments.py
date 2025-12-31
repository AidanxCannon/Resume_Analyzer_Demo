from flask import Blueprint, g, jsonify, request

from models.requests import CheckoutSessionRequest
from services.exceptions import ServiceError
from services.payment_service import create_checkout_session, process_webhook
from utils.auth import jwt_required

payments_bp = Blueprint("payments", __name__, url_prefix="/payments")


@payments_bp.route("/create-checkout-session", methods=["POST"])
@jwt_required
def create_checkout_session_route():
    payload = request.get_json(silent=True)
    data, errors = CheckoutSessionRequest.from_dict(payload)
    if errors:
        return jsonify({"error": {"code": 400, "message": errors}}), 400

    current_user_id = getattr(g, "current_user_id", None)
    token_email = (getattr(g, "jwt_payload", {}) or {}).get("email", "").lower()
    request_email = data.email.lower()
    if token_email and token_email != request_email:
        return (
            jsonify(
                {
                    "error": {
                        "code": 403,
                        "message": "Authenticated user email does not match request payload.",
                    }
                }
            ),
            403,
        )
    if current_user_id is None:
        return (
            jsonify({"error": {"code": 401, "message": "Authentication required."}}),
            401,
        )

    try:
        response = create_checkout_session(
            user_id=current_user_id,
            plan_type=data.plan_type,
        )
        return jsonify(response), 200
    except ServiceError as exc:
        return (
            jsonify({"error": {"code": 502, "message": str(exc)}}),
            502,
        )


@payments_bp.route("/stripe-webhook", methods=["POST"])
def stripe_webhook_route():
    signature = request.headers.get("Stripe-Signature")
    if not signature:
        return (
            jsonify({"error": {"code": 400, "message": "Missing Stripe signature."}}),
            400,
        )

    payload = request.get_data()
    try:
        result = process_webhook(payload, signature)
        return jsonify(result), 200
    except ServiceError as exc:
        return (
            jsonify({"error": {"code": 400, "message": str(exc)}}),
            400,
        )

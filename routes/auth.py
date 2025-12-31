from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
import bcrypt
import jwt

from models.db import db_session
from models.payment import User
from utils.auth import REFRESH_SECRET, create_access_token, create_refresh_token, decode_token

auth_bp = Blueprint("auth", __name__, url_prefix="")


def _validate_credentials(payload: dict | None):
    if not isinstance(payload, dict):
        return None, None, "Request body must be a JSON object."
    email = payload.get("email")
    password = payload.get("password")
    if not email or not password:
        return None, None, "Email and password are required."
    return email.strip().lower(), password, None


@auth_bp.route("/register", methods=["POST"])
def register():
    payload = request.get_json(silent=True)
    email, password, error = _validate_credentials(payload)
    if error:
        return jsonify({"success": False, "message": error}), 400

    try:
        with db_session() as session:
            existing_user = (
                session.execute(select(User).where(User.email == email))
                .scalar_one_or_none()
            )
            if existing_user:
                return (
                    jsonify({"success": False, "message": "User already exists"}),
                    409,
                )

            password_hash = bcrypt.hashpw(
                password.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")

            user = User(email=email, password_hash=password_hash)
            session.add(user)

        return jsonify({"success": True, "message": "User registered successfully"}), 201
    except (SQLAlchemyError, ValueError) as exc:
        return jsonify({"success": False, "message": f"Database error: {exc}"}), 500


@auth_bp.route("/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True)
    email, password, error = _validate_credentials(payload)
    if error:
        return jsonify({"success": False, "message": error}), 400

    try:
        with db_session() as session:
            user = (
                session.execute(select(User).where(User.email == email))
                .scalar_one_or_none()
            )
            if not user:
                return jsonify({"error": "Invalid credentials"}), 401

            password_hash = user.password_hash
            user_id = user.id

        if not bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8")):
            return jsonify({"error": "Invalid credentials"}), 401

        access_token = create_access_token(user_id, email)
        refresh_token = create_refresh_token(user_id, email)

        return (
            jsonify(
                {
                    "success": True,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                }
            ),
            200,
        )
    except SQLAlchemyError as exc:
        return jsonify({"success": False, "message": f"Database error: {exc}"}), 500


@auth_bp.route("/refresh", methods=["POST"])
def refresh():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or "refresh_token" not in payload:
        return jsonify({"error": "Refresh token is required"}), 400

    refresh_token = payload["refresh_token"]

    try:
        data = decode_token(refresh_token, REFRESH_SECRET)
    except jwt.ExpiredSignatureError:
        return jsonify({"error": "Invalid or expired refresh token"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"error": "Invalid or expired refresh token"}), 401

    user_id = data.get("sub")
    email = data.get("email")
    if user_id is None or email is None:
        return jsonify({"error": "Invalid or expired refresh token"}), 401

    try:
        with db_session() as session:
            user_exists = (
                session.execute(select(User).where(User.id == user_id))
                .scalar_one_or_none()
            )
        if not user_exists:
            return jsonify({"error": "Invalid or expired refresh token"}), 401

        new_access_token = create_access_token(int(user_id), email)
        return jsonify({"success": True, "access_token": new_access_token}), 200
    except SQLAlchemyError as exc:
        return jsonify({"success": False, "message": f"Database error: {exc}"}), 500


@auth_bp.route("/reset_password", methods=["POST"])
@auth_bp.route("/auth/reset-password", methods=["POST"])
def reset_password():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    email = (payload.get("email") or "").strip().lower()
    new_password = payload.get("new_password") or ""
    token = payload.get("token")
    if token and not email:
        try:
            data = decode_token(token, REFRESH_SECRET)
            email = data.get("email", email)
        except jwt.PyJWTError:
            return jsonify({"error": "Invalid or expired reset token."}), 401
    if not email or not new_password:
        return jsonify({"error": "Email and new password are required."}), 400
    if len(new_password) < 8:
        return jsonify({"error": "New password must be at least 8 characters long."}), 400

    try:
        with db_session() as session:
            user = (
                session.execute(select(User).where(User.email == email))
                .scalar_one_or_none()
            )
            if not user:
                return jsonify({"error": "Account not found."}), 404

            user.password_hash = bcrypt.hashpw(
                new_password.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")

        return jsonify({"success": True, "message": "Password updated successfully."}), 200
    except SQLAlchemyError as exc:
        return jsonify({"success": False, "message": f"Database error: {exc}"}), 500

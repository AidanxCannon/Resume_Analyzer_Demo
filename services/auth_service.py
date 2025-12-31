from __future__ import annotations

import bcrypt
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from models.db import db_session
from models.payment import User
from services.exceptions import ServiceError
from utils.auth import create_access_token, create_refresh_token


class AuthError(ServiceError):
    """Raised when authentication or registration fails."""


def _hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def _verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def register_user(email: str, password: str) -> dict:
    email_normalized = email.strip().lower()
    try:
        with db_session() as session:
            existing_user = (
                session.execute(select(User).where(User.email == email_normalized))
                .scalar_one_or_none()
            )
            if existing_user is not None:
                raise AuthError("An account with this email already exists.")

            user = User(
                email=email_normalized,
                password_hash=_hash_password(password),
            )
            session.add(user)
            session.flush()

            return {
                "access_token": create_access_token(user.id, user.email),
                "refresh_token": create_refresh_token(user.id, user.email),
                "user": {"id": user.id, "email": user.email},
            }
    except SQLAlchemyError as exc:
        raise AuthError(f"Database error during registration: {exc}") from exc


def authenticate_user(email: str, password: str) -> dict:
    email_normalized = email.strip().lower()
    try:
        with db_session() as session:
            user = (
                session.execute(select(User).where(User.email == email_normalized))
                .scalar_one_or_none()
            )
            if user is None or not _verify_password(password, user.password_hash):
                raise AuthError("Invalid email or password.")

            return {
                "access_token": create_access_token(user.id, user.email),
                "refresh_token": create_refresh_token(user.id, user.email),
                "user": {"id": user.id, "email": user.email},
            }
    except SQLAlchemyError as exc:
        raise AuthError(f"Database error during authentication: {exc}") from exc

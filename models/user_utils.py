from __future__ import annotations

import os
from typing import Tuple

import bcrypt
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from models.db import db_session
from models.payment import User


def _generate_placeholder_password_hash() -> str:
    random_bytes = os.urandom(16)
    hashed = bcrypt.hashpw(random_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def get_or_create_user_by_email(email: str) -> Tuple[User, bool]:
    """
    Retrieve an existing user by email or create a new record if none exists.

    Args:
        email: Email address to look up. Case-insensitive.

    Returns:
        A tuple of (user, created) where created indicates whether a new user was inserted.
    """
    if not email or not email.strip():
        raise ValueError("Email must be a non-empty string.")

    normalized_email = email.strip().lower()

    try:
        with db_session() as session:
            user = (
                session.execute(select(User).where(User.email == normalized_email))
                .scalar_one_or_none()
            )
            if user:
                return user, False

            user = User(
                email=normalized_email,
                password_hash=_generate_placeholder_password_hash(),
            )
            session.add(user)
            session.flush()
            return user, True
    except SQLAlchemyError as exc:
        raise RuntimeError(f"Database error while accessing user record: {exc}") from exc

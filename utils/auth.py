from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Callable, Dict, TypeVar, cast

import jwt
from flask import g, jsonify, request

TCallable = TypeVar("TCallable", bound=Callable[..., Any])

JWT_ALGORITHM = "HS256"
ACCESS_SECRET = os.getenv("ACCESS_SECRET", "access_secret")
REFRESH_SECRET = os.getenv("REFRESH_SECRET", "refresh_secret")


def _encode_token(payload: Dict[str, Any], secret: str, expires_in: int) -> str:
    now = datetime.now(timezone.utc)
    data = payload.copy()
    data.update(
        {
            "iat": now,
            "nbf": now,
            "exp": now + timedelta(seconds=expires_in),
        }
    )

    token = jwt.encode(data, secret, algorithm=JWT_ALGORITHM)
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    return token


def create_access_token(user_id: int, email: str, expires_in: int = 900) -> str:
    return _encode_token({"sub": user_id, "email": email}, ACCESS_SECRET, expires_in)


def create_refresh_token(user_id: int, email: str, expires_in: int = 604800) -> str:
    return _encode_token({"sub": user_id, "email": email}, REFRESH_SECRET, expires_in)


def decode_token(token: str, secret: str, verify_exp: bool = True) -> Dict[str, Any]:
    return cast(
        Dict[str, Any],
        jwt.decode(
            token,
            secret,
            algorithms=[JWT_ALGORITHM],
            options={"verify_exp": verify_exp},
        ),
    )


def jwt_required(func: TCallable) -> TCallable:
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Invalid token"}), 401

        token = auth_header.split(" ", 1)[1].strip()
        if not token:
            return jsonify({"error": "Invalid token"}), 401

        try:
            payload = decode_token(token, ACCESS_SECRET)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        g.jwt_payload = payload
        g.current_user_id = payload.get("sub")
        return func(*args, **kwargs)

    return cast(TCallable, wrapper)

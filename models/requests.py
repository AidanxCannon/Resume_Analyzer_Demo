from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple


def _validate_string_field(
    payload: dict, field_name: str
) -> Tuple[Optional[str], Optional[str]]:
    value = payload.get(field_name)
    if value is None:
        return None, f"Missing required field '{field_name}'."
    if not isinstance(value, str) or not value.strip():
        return None, f"Field '{field_name}' must be a non-empty string."
    return value.strip(), None


@dataclass
class ResumeJobRequest:
    resume_text: str
    job_description: str

    @classmethod
    def from_dict(
        cls, payload: Optional[dict]
    ) -> Tuple[Optional["ResumeJobRequest"], Optional[str]]:
        if not isinstance(payload, dict):
            return None, "Request body must be a JSON object."

        resume_text, resume_error = _validate_string_field(payload, "resume_text")
        if resume_error:
            return None, resume_error

        job_description, job_error = _validate_string_field(
            payload, "job_description"
        )
        if job_error:
            return None, job_error

        return cls(resume_text=resume_text, job_description=job_description), None


@dataclass
class ResumeOnlyRequest:
    resume_text: str

    @classmethod
    def from_dict(
        cls, payload: Optional[dict]
    ) -> Tuple[Optional["ResumeOnlyRequest"], Optional[str]]:
        if not isinstance(payload, dict):
            return None, "Request body must be a JSON object."

        resume_text, resume_error = _validate_string_field(payload, "resume_text")
        if resume_error:
            return None, resume_error

        return cls(resume_text=resume_text), None


@dataclass
class CheckoutSessionRequest:
    email: str
    plan_type: str

    @classmethod
    def from_dict(
        cls, payload: Optional[dict]
    ) -> Tuple[Optional["CheckoutSessionRequest"], Optional[str]]:
        if not isinstance(payload, dict):
            return None, "Request body must be a JSON object."

        email, email_error = _validate_string_field(payload, "email")
        if email_error:
            return None, email_error

        plan_type, plan_error = _validate_string_field(payload, "plan_type")
        if plan_error:
            return None, plan_error

        normalized_plan = plan_type.lower()
        if normalized_plan not in {"one_time", "subscription"}:
            return None, "plan_type must be either 'one_time' or 'subscription'."

        return cls(email=email, plan_type=normalized_plan), None


@dataclass
class AuthRequest:
    email: str
    password: str

    @classmethod
    def from_dict(
        cls, payload: Optional[dict]
    ) -> Tuple[Optional["AuthRequest"], Optional[str]]:
        if not isinstance(payload, dict):
            return None, "Request body must be a JSON object."

        email, email_error = _validate_string_field(payload, "email")
        if email_error:
            return None, email_error

        password, password_error = _validate_string_field(payload, "password")
        if password_error:
            return None, password_error

        if len(password) < 8:
            return None, "Password must be at least 8 characters long."

        return cls(email=email.lower(), password=password), None

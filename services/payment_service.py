from __future__ import annotations

import os
from typing import Any, Dict

import stripe
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload

from models.db import db_session
from models.payment import PaymentSession, PaymentStatus, PlanType, User
from services.exceptions import ServiceError

_CHECKOUT_MODE_MAP = {
    PlanType.ONE_TIME: {
        "mode": "payment",
        "line_items": [
            {
                "price_data": {
                    "currency": "usd",
                    "unit_amount": 999,
                    "product_data": {"name": "Resume Analyzer - Single Use"},
                },
                "quantity": 1,
            }
        ],
    },
    PlanType.SUBSCRIPTION: {
        "mode": "subscription",
        "line_items": [
            {
                "price_data": {
                    "currency": "usd",
                    "unit_amount": 1999,
                    "recurring": {"interval": "month"},
                    "product_data": {"name": "Resume Analyzer - Unlimited"},
                },
                "quantity": 1,
            }
        ],
    },
}


def _set_stripe_api_key() -> None:
    stripe_secret = os.getenv("STRIPE_SECRET_KEY")
    if not stripe_secret:
        raise ServiceError("STRIPE_SECRET_KEY environment variable is not set.")
    stripe.api_key = stripe_secret


def _get_checkout_urls() -> Dict[str, str]:
    success_url = os.getenv("STRIPE_SUCCESS_URL")
    cancel_url = os.getenv("STRIPE_CANCEL_URL")
    if not success_url or not cancel_url:
        raise ServiceError(
            "STRIPE_SUCCESS_URL and STRIPE_CANCEL_URL environment variables must be set."
        )
    return {"success_url": success_url, "cancel_url": cancel_url}


def create_checkout_session(user_id: int, plan_type: str) -> Dict[str, Any]:
    try:
        plan_enum = PlanType(plan_type)
    except ValueError as exc:
        raise ServiceError("Unsupported plan_type provided.") from exc

    config = _CHECKOUT_MODE_MAP[plan_enum]
    urls = _get_checkout_urls()
    _set_stripe_api_key()

    try:
        with db_session() as session_db:
            user = (
                session_db.execute(
                    select(User).where(User.id == user_id)
                ).scalar_one_or_none()
            )
            if user is None:
                raise ServiceError("User account not found.")
            customer_email = user.email
    except SQLAlchemyError as exc:
        raise ServiceError(f"Database error while locating user: {exc}") from exc

    try:
        stripe_session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            mode=config["mode"],
            line_items=config["line_items"],
            customer_email=customer_email,
            success_url=f"{urls['success_url']}?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=urls["cancel_url"],
        )
    except stripe.error.StripeError as exc:
        raise ServiceError(f"Failed to create Stripe checkout session: {exc}") from exc

    try:
        with db_session() as session_db:
            payment_record = PaymentSession(
                user_id=user_id,
                stripe_session_id=stripe_session.id,
                status=PaymentStatus.PENDING,
            )
            session_db.add(payment_record)
    except SQLAlchemyError as exc:
        raise ServiceError(
            f"Database error while recording payment session: {exc}"
        ) from exc

    return {"checkout_url": stripe_session.url}


def process_webhook(payload: bytes, sig_header: str) -> Dict[str, Any]:
    _set_stripe_api_key()
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
    if not webhook_secret:
        raise ServiceError("STRIPE_WEBHOOK_SECRET environment variable is not set.")

    payload_str: str
    if isinstance(payload, bytes):
        try:
            payload_str = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ServiceError("Unable to decode webhook payload.") from exc
    else:
        payload_str = payload

    try:
        event = stripe.Webhook.construct_event(
            payload=payload_str, sig_header=sig_header, secret=webhook_secret
        )
    except ValueError as exc:
        raise ServiceError("Invalid payload received from Stripe.") from exc
    except stripe.error.SignatureVerificationError as exc:
        raise ServiceError("Stripe signature verification failed.") from exc

    event_type = event.get("type")
    data_object = event.get("data", {}).get("object", {})
    session_id = data_object.get("id")

    if not session_id:
        raise ServiceError("Webhook payload missing session identifier.")

    if event_type in {
        "checkout.session.completed",
        "checkout.session.async_payment_succeeded",
    }:
        _handle_checkout_complete(data_object)
        return {"status": "success", "message": "Access activated."}

    if event_type in {
        "checkout.session.async_payment_failed",
        "checkout.session.expired",
    }:
        _handle_checkout_failure(data_object)
        return {"status": "success", "message": "Payment marked as failed."}

    return {"status": "ignored"}


def _handle_checkout_complete(session_data: Dict[str, Any]) -> None:
    session_id = session_data.get("id")
    customer_id = session_data.get("customer")
    mode = session_data.get("mode", "payment")
    plan = PlanType.SUBSCRIPTION if mode == "subscription" else PlanType.ONE_TIME

    try:
        with db_session() as session_db:
            payment_session = (
                session_db.execute(
                    select(PaymentSession)
                    .options(joinedload(PaymentSession.user))
                    .where(PaymentSession.stripe_session_id == session_id)
                ).scalar_one_or_none()
            )
            if payment_session is None:
                raise ServiceError(
                    f"Payment session with id {session_id} not found in database."
                )

            payment_session.status = PaymentStatus.COMPLETED

            user = payment_session.user
            if user is None:
                raise ServiceError("Associated user record missing for payment session.")

            user.plan_type = plan
            if customer_id:
                user.stripe_customer_id = customer_id
    except SQLAlchemyError as exc:
        raise ServiceError(f"Database error while completing session: {exc}") from exc


def _handle_checkout_failure(session_data: Dict[str, Any]) -> None:
    session_id = session_data.get("id")

    try:
        with db_session() as session_db:
            payment_session = (
                session_db.execute(
                    select(PaymentSession).where(
                        PaymentSession.stripe_session_id == session_id
                    )
                ).scalar_one_or_none()
            )
            if payment_session is None:
                return
            payment_session.status = PaymentStatus.FAILED
    except SQLAlchemyError as exc:
        raise ServiceError(f"Database error while failing session: {exc}") from exc

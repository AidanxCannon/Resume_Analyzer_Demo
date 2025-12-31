from __future__ import annotations

import enum
from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship

from models.db import Base


class PlanType(str, enum.Enum):
    ONE_TIME = "one_time"
    SUBSCRIPTION = "subscription"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    plan_type = Column(Enum(PlanType), nullable=True)
    stripe_customer_id = Column(String, nullable=True)

    payment_sessions = relationship(
        "PaymentSession", back_populates="user", cascade="all, delete-orphan"
    )
    resume_history = relationship(
        "ResumeHistory", back_populates="user", cascade="all, delete-orphan"
    )


class PaymentSession(Base):
    __tablename__ = "payment_sessions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    stripe_session_id = Column(String, unique=True, nullable=False, index=True)
    status = Column(Enum(PaymentStatus), nullable=False, default=PaymentStatus.PENDING)

    user = relationship("User", back_populates="payment_sessions")


class ResumeHistory(Base):
    __tablename__ = "resume_history"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    resume_text = Column(Text, nullable=False)
    job_desc = Column(Text, nullable=False)
    analysis_result = Column(JSON, nullable=True)

    user = relationship("User", back_populates="resume_history")

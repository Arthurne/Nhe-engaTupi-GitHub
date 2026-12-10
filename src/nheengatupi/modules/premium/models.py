"""Modelos ORM para planos transparentes e adesão demonstrativa sem cobrança real (US10)."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nheengatupi.core.database import Base
from nheengatupi.shared.mixins import TimestampMixin


class SubscriptionStatus(StrEnum):
    """Status da assinatura demonstrativa/controlada do usuário."""

    ACTIVE = "active"
    CANCELED = "canceled"


class SubscriptionPlan(Base, TimestampMixin):
    """Plano de acesso com preço demonstrativo explícito e condições transparentes (UE05)."""

    __tablename__ = "subscription_plans"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    price_display: Mapped[str] = mapped_column(String(200), nullable=False)
    billing_period_label: Mapped[str] = mapped_column(String(120), nullable=False)
    conditions_text: Mapped[str] = mapped_column(Text, nullable=False)
    benefits_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_premium_tier: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_demo_pricing: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class UserSubscription(Base, TimestampMixin):
    """Vínculo controlado de acesso Premium sem integração financeira real neste estágio."""

    __tablename__ = "user_subscriptions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("subscription_plans.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[SubscriptionStatus] = mapped_column(
        Enum(SubscriptionStatus, name="subscription_status_enum", native_enum=False),
        default=SubscriptionStatus.ACTIVE,
        nullable=False,
    )
    confirmed_terms: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    plan: Mapped[SubscriptionPlan] = relationship()

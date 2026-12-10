"""Modelos ORM para metas individuais e transações de pontos (US08, UE08, UE18, UE23)."""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from nheengatupi.core.database import Base
from nheengatupi.shared.mixins import TimestampMixin, utc_now


class StudyGoalProfile(Base, TimestampMixin):
    """Meta individual configurável e total acumulado sem punições."""

    __tablename__ = "study_goal_profiles"
    __table_args__ = (
        CheckConstraint(
            "daily_lesson_goal >= 1 AND daily_lesson_goal <= 10",
            name="daily_lesson_goal_range",
        ),
        CheckConstraint(
            "daily_points_goal >= 10 AND daily_points_goal <= 200",
            name="daily_points_goal_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    total_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    daily_lesson_goal: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    daily_points_goal: Mapped[int] = mapped_column(Integer, default=20, nullable=False)


class PointTransaction(Base, TimestampMixin):
    """Extrato transparente e idempotente de pontos concedidos por atividade (UE23)."""

    __tablename__ = "point_transactions"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "source_type",
            "source_id",
            name="uq_point_transaction_idempotent",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_type: Mapped[str] = mapped_column(String(60), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(250), nullable=False)
    awarded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True,
    )

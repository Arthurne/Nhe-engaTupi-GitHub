"""Modelos ORM para registro de pacotes offline e histórico de sincronização (US07)."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nheengatupi.core.database import Base
from nheengatupi.shared.mixins import TimestampMixin, utc_now


class OfflinePackageLog(Base, TimestampMixin):
    """Registro de disponibilidade e sincronização de pacote offline por usuário e lição."""

    __tablename__ = "offline_package_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_offline_package_user_lesson"),
        CheckConstraint("package_size_bytes >= 0", name="offline_package_size_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    content_version: Mapped[str] = mapped_column(String(32), nullable=False)
    package_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    downloaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    lesson = relationship("Lesson")

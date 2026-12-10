"""Mixins ORM para carimbos temporais e proveniência ética obrigatória."""

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from nheengatupi.shared.enums import ValidationStatus


def utc_now() -> datetime:
    """Retorna timestamp UTC consciente de fuso horário."""
    return datetime.now(UTC)


class TimestampMixin:
    """Adiciona controle de criação e atualização em UTC."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


class ProvenanceMixin:
    """Metadados éticos e editoriais exigidos para todo conteúdo linguístico e cultural."""

    source_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    usage_context: Mapped[str] = mapped_column(Text, nullable=False)
    linguistic_variant: Mapped[str | None] = mapped_column(String(120), nullable=True)
    uncertainty_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_status: Mapped[ValidationStatus] = mapped_column(
        Enum(ValidationStatus, name="validation_status_enum", native_enum=False),
        default=ValidationStatus.RASCUNHO,
        nullable=False,
        index=True,
    )
    validated_by: Mapped[str | None] = mapped_column(String(150), nullable=True)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

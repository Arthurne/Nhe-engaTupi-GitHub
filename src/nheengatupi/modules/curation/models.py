"""Modelos ORM para sinalização de erros (UE13) e auditoria de curadoria (UE03)."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from nheengatupi.core.database import Base
from nheengatupi.shared.enums import ValidationStatus
from nheengatupi.shared.mixins import TimestampMixin


class ReportTargetType(StrEnum):
    """Tipos de conteúdo que podem receber sinalização de erro ou contextualização."""

    LESSON = "lesson"
    QUIZ_QUESTION = "quiz_question"
    CULTURAL_ARTICLE = "cultural_article"
    AUDIO_ASSET = "audio_asset"
    DICTIONARY_ENTRY = "dictionary_entry"
    EVERYDAY_PHRASE = "everyday_phrase"
    OTHER = "other"


class ReportStatus(StrEnum):
    """Estados do fluxo de tratamento de ocorrências pela equipe."""

    OPEN = "open"
    REVIEWING = "reviewing"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class ContentReport(Base, TimestampMixin):
    """Sinalização enviada por pessoa usuária sobre erro ou contextualização (UE13)."""

    __tablename__ = "content_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    target_type: Mapped[ReportTargetType] = mapped_column(
        Enum(ReportTargetType, name="report_target_type_enum", native_enum=False),
        nullable=False,
        index=True,
    )
    target_reference: Mapped[str] = mapped_column(String(200), nullable=False)
    reporter_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, name="report_status_enum", native_enum=False),
        default=ReportStatus.OPEN,
        nullable=False,
        index=True,
    )
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CurationAuditLog(Base, TimestampMixin):
    """Registro de transições editoriais entre os 5 estados de conteúdo."""

    __tablename__ = "curation_audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    target_type: Mapped[ReportTargetType] = mapped_column(
        Enum(ReportTargetType, name="audit_target_type_enum", native_enum=False),
        nullable=False,
    )
    target_reference: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    from_status: Mapped[ValidationStatus] = mapped_column(
        Enum(ValidationStatus, name="audit_from_status_enum", native_enum=False),
        nullable=False,
    )
    to_status: Mapped[ValidationStatus] = mapped_column(
        Enum(ValidationStatus, name="audit_to_status_enum", native_enum=False),
        nullable=False,
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)


class ContentSource(Base, TimestampMixin):
    """Fonte bibliográfica, documental ou comunitária que respalda conteúdos do sistema."""

    __tablename__ = "content_sources"
    __table_args__ = (
        CheckConstraint(
            "publication_year IS NULL OR (publication_year >= 1500 AND publication_year <= 2100)",
            name="publication_year_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    author_or_institution: Mapped[str] = mapped_column(String(200), nullable=False)
    publication_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_type: Mapped[str] = mapped_column(String(60), default="bibliografica", nullable=False)
    reference_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_verified_source: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ContentValidation(Base, TimestampMixin):
    """Registro relacional do estado editorial e validação humana de um conteúdo."""

    __tablename__ = "content_validations"
    __table_args__ = (
        UniqueConstraint("content_type", "content_id", name="uq_content_validations_target"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_type: Mapped[ReportTargetType] = mapped_column(
        Enum(ReportTargetType, name="validation_content_type_enum", native_enum=False),
        nullable=False,
        index=True,
    )
    content_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[ValidationStatus] = mapped_column(
        Enum(ValidationStatus, name="validation_record_status_enum", native_enum=False),
        default=ValidationStatus.RASCUNHO,
        nullable=False,
        index=True,
    )
    validator_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    validator_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    validation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

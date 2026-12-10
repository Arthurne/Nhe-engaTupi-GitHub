"""Modelo ORM para ativos de áudio associados a palavras e lições (US04)."""

import uuid

from sqlalchemy import CheckConstraint, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from nheengatupi.core.database import Base
from nheengatupi.shared.mixins import ProvenanceMixin, TimestampMixin


class AudioAsset(Base, TimestampMixin, ProvenanceMixin):
    """Arquivo de áudio de pronúncia com transcrição obrigatória e proveniência (UE06, UE17)."""

    __tablename__ = "audio_assets"
    __table_args__ = (
        CheckConstraint("duration_ms IS NULL OR duration_ms >= 0", name="duration_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    mime_type: Mapped[str] = mapped_column(String(80), default="audio/mpeg", nullable=False)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    transcript_tupi: Mapped[str] = mapped_column(String(300), nullable=False)
    speaker_or_source: Mapped[str] = mapped_column(String(200), nullable=False)

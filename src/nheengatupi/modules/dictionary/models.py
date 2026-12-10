"""Modelos ORM para dicionário Tupi-Português (US09), frases (US11) e histórico."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nheengatupi.core.database import Base
from nheengatupi.shared.mixins import ProvenanceMixin, TimestampMixin, utc_now

if TYPE_CHECKING:
    from nheengatupi.modules.audio.models import AudioAsset


class DictionaryEntry(Base, TimestampMixin, ProvenanceMixin):
    """Verbete do dicionário Tupi-Português preservando grafia original acentuada."""

    __tablename__ = "dictionary_entries"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    term_tupi: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    normalized_term: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    meaning_pt: Mapped[str] = mapped_column(String(400), nullable=False)
    normalized_meaning: Mapped[str] = mapped_column(String(400), nullable=False, index=True)
    grammatical_class: Mapped[str | None] = mapped_column(String(80), nullable=True)
    example_usage: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    audio_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("audio_assets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    audio: Mapped["AudioAsset | None"] = relationship()


class EverydayPhrase(Base, TimestampMixin, ProvenanceMixin):
    """Frase cotidiana organizada por categoria com contexto e validação prévia (US11)."""

    __tablename__ = "everyday_phrases"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    phrase_tupi: Mapped[str] = mapped_column(Text, nullable=False)
    translation_pt: Mapped[str] = mapped_column(Text, nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    audio_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("audio_assets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    audio: Mapped["AudioAsset | None"] = relationship()


class DictionarySearchHistory(Base, TimestampMixin):
    """Histórico privado de consultas ao dicionário para usuários autenticados."""

    __tablename__ = "dictionary_search_history"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    query_text: Mapped[str] = mapped_column(String(120), nullable=False)
    searched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True,
    )

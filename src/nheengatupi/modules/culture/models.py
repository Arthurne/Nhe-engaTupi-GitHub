"""Modelo ORM para artigos históricos e culturais indígenas (US03)."""

import uuid

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from nheengatupi.core.database import Base
from nheengatupi.shared.mixins import ProvenanceMixin, TimestampMixin


class CulturalArticle(Base, TimestampMixin, ProvenanceMixin):
    """Conteúdo histórico-cultural com proveniência, referências e diversidade."""

    __tablename__ = "cultural_articles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    cultural_region_or_people: Mapped[str | None] = mapped_column(String(200), nullable=True)
    references_list: Mapped[str | None] = mapped_column(Text, nullable=True)
    lesson_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lessons.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

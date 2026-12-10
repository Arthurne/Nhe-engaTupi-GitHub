"""Modelos ORM para lições básicas e etapas de aprendizagem (US01)."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nheengatupi.core.database import Base
from nheengatupi.shared.mixins import ProvenanceMixin, TimestampMixin

if TYPE_CHECKING:
    from nheengatupi.modules.audio.models import AudioAsset


class LearningModule(Base, TimestampMixin, ProvenanceMixin):
    """Módulo temático de aprendizagem que agrupa lições progressivas."""

    __tablename__ = "learning_modules"
    __table_args__ = (CheckConstraint("display_order >= 1", name="display_order_positive"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False, index=True)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    lessons: Mapped[list["Lesson"]] = relationship(
        back_populates="module",
        order_by="Lesson.level_order",
    )


class Lesson(Base, TimestampMixin, ProvenanceMixin):
    """Lição introdutória organizada em etapas curtas e progressivas."""

    __tablename__ = "lessons"
    __table_args__ = (CheckConstraint("level_order >= 1", name="level_order_positive"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    module_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("learning_modules.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="Introdução", nullable=False)
    level_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False, index=True)
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    offline_compatible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    module: Mapped[LearningModule | None] = relationship(back_populates="lessons")
    steps: Mapped[list["LessonStep"]] = relationship(
        back_populates="lesson",
        order_by="LessonStep.step_order",
        cascade="all, delete-orphan",
    )
    vocabulary_words: Mapped[list["VocabularyWord"]] = relationship(
        back_populates="lesson",
        order_by="VocabularyWord.word_tupi",
    )


class LessonStep(Base, TimestampMixin, ProvenanceMixin):
    """Etapa individual de uma lição com grafia escrita e contexto."""

    __tablename__ = "lesson_steps"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content_body: Mapped[str] = mapped_column(Text, nullable=False)
    tupi_term: Mapped[str | None] = mapped_column(String(200), nullable=True)
    portuguese_meaning: Mapped[str | None] = mapped_column(String(300), nullable=True)
    audio_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("audio_assets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    lesson: Mapped[Lesson] = relationship(back_populates="steps")
    audio: Mapped["AudioAsset | None"] = relationship()


class VocabularyWord(Base, TimestampMixin, ProvenanceMixin):
    """Palavra de vocabulário vinculada a lição e fonte de conteúdo validada."""

    __tablename__ = "vocabulary_words"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    audio_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("audio_assets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    word_tupi: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    normalized_word: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    translation_pt: Mapped[str] = mapped_column(String(300), nullable=False)
    grammatical_note: Mapped[str | None] = mapped_column(String(150), nullable=True)
    example_phrase: Mapped[str | None] = mapped_column(Text, nullable=True)

    lesson: Mapped[Lesson | None] = relationship(back_populates="vocabulary_words")
    audio: Mapped["AudioAsset | None"] = relationship()

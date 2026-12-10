"""Modelos ORM para questões de quiz, alternativas, respostas e tentativas (US02)."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from nheengatupi.core.database import Base
from nheengatupi.shared.mixins import ProvenanceMixin, TimestampMixin


class QuizAttemptStatus(StrEnum):
    """Estado de uma tentativa de quiz."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class QuizQuestion(Base, TimestampMixin, ProvenanceMixin):
    """Questão de quiz vinculada a uma lição com explicação educativa obrigatória (UE20)."""

    __tablename__ = "quiz_questions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_text: Mapped[str] = mapped_column(Text, nullable=False)

    options: Mapped[list["QuizOption"]] = relationship(
        back_populates="question",
        order_by="QuizOption.option_order",
        cascade="all, delete-orphan",
    )


class QuizOption(Base, TimestampMixin):
    """Alternativa de resposta de uma questão de quiz."""

    __tablename__ = "quiz_options"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("quiz_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    option_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    option_text: Mapped[str] = mapped_column(String(300), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    question: Mapped[QuizQuestion] = relationship(back_populates="options")


class QuizAttempt(Base, TimestampMixin):
    """Registro privado de tentativa de quiz para usuários autenticados (US02/US05)."""

    __tablename__ = "quiz_attempts"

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
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[QuizAttemptStatus] = mapped_column(
        Enum(QuizAttemptStatus, name="quiz_attempt_status_enum", native_enum=False),
        default=QuizAttemptStatus.IN_PROGRESS,
        nullable=False,
    )
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    lesson = relationship("Lesson")
    answers: Mapped[list["QuizAnswerRecord"]] = relationship(
        back_populates="attempt",
        cascade="all, delete-orphan",
    )


class QuizAnswerRecord(Base, TimestampMixin):
    """Resposta individual persistida no backend para correção sem confiança no navegador."""

    __tablename__ = "quiz_answer_records"
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_quiz_answer_attempt_question"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("quiz_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    selected_option_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("quiz_options.id", ondelete="CASCADE"),
        nullable=False,
    )
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    attempt: Mapped[QuizAttempt] = relationship(back_populates="answers")

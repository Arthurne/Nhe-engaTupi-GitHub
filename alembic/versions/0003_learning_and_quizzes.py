"""Tabelas de lições básicas, etapas, questões de quiz, alternativas e tentativas.

Revision ID: 0003_learning_and_quizzes
Revises: 0002_curation_reports
Create Date: 2026-11-30 12:50:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_learning_and_quizzes"
down_revision: str | Sequence[str] | None = "0002_curation_reports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _provenance_columns() -> list[sa.Column]:
    return [
        sa.Column("source_reference", sa.String(length=500), nullable=False),
        sa.Column("usage_context", sa.Text(), nullable=False),
        sa.Column("linguistic_variant", sa.String(length=120), nullable=True),
        sa.Column("uncertainty_note", sa.Text(), nullable=True),
        sa.Column(
            "validation_status",
            sa.Enum(
                "rascunho",
                "pendente_validacao",
                "validado",
                "rejeitado",
                "arquivado",
                name="validation_status_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("validated_by", sa.String(length=150), nullable=True),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_demo_data", sa.Boolean(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "lessons",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("level_order", sa.Integer(), nullable=False),
        sa.Column("is_premium", sa.Boolean(), nullable=False),
        sa.Column("offline_compatible", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lessons")),
    )
    op.create_index(op.f("ix_lessons_level_order"), "lessons", ["level_order"], unique=False)
    op.create_index(op.f("ix_lessons_slug"), "lessons", ["slug"], unique=True)
    op.create_index(
        op.f("ix_lessons_validation_status"),
        "lessons",
        ["validation_status"],
        unique=False,
    )

    op.create_table(
        "lesson_steps",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("lesson_id", sa.Uuid(), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content_body", sa.Text(), nullable=False),
        sa.Column("tupi_term", sa.String(length=200), nullable=True),
        sa.Column("portuguese_meaning", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lessons.id"],
            name=op.f("fk_lesson_steps_lesson_id_lessons"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lesson_steps")),
    )
    op.create_index(op.f("ix_lesson_steps_lesson_id"), "lesson_steps", ["lesson_id"], unique=False)
    op.create_index(
        op.f("ix_lesson_steps_validation_status"),
        "lesson_steps",
        ["validation_status"],
        unique=False,
    )

    op.create_table(
        "quiz_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("lesson_id", sa.Uuid(), nullable=False),
        sa.Column("question_order", sa.Integer(), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("explanation_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lessons.id"],
            name=op.f("fk_quiz_questions_lesson_id_lessons"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quiz_questions")),
    )
    op.create_index(
        op.f("ix_quiz_questions_lesson_id"),
        "quiz_questions",
        ["lesson_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_quiz_questions_validation_status"),
        "quiz_questions",
        ["validation_status"],
        unique=False,
    )

    op.create_table(
        "quiz_options",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("option_order", sa.Integer(), nullable=False),
        sa.Column("option_text", sa.String(length=300), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["quiz_questions.id"],
            name=op.f("fk_quiz_options_question_id_quiz_questions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quiz_options")),
    )
    op.create_index(
        op.f("ix_quiz_options_question_id"),
        "quiz_options",
        ["question_id"],
        unique=False,
    )

    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("lesson_id", sa.Uuid(), nullable=False),
        sa.Column("total_questions", sa.Integer(), nullable=False),
        sa.Column("correct_answers", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lessons.id"],
            name=op.f("fk_quiz_attempts_lesson_id_lessons"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_quiz_attempts_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quiz_attempts")),
    )
    op.create_index(
        op.f("ix_quiz_attempts_lesson_id"),
        "quiz_attempts",
        ["lesson_id"],
        unique=False,
    )
    op.create_index(op.f("ix_quiz_attempts_user_id"), "quiz_attempts", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_quiz_attempts_user_id"), table_name="quiz_attempts")
    op.drop_index(op.f("ix_quiz_attempts_lesson_id"), table_name="quiz_attempts")
    op.drop_table("quiz_attempts")
    op.drop_index(op.f("ix_quiz_options_question_id"), table_name="quiz_options")
    op.drop_table("quiz_options")
    op.drop_index(op.f("ix_quiz_questions_validation_status"), table_name="quiz_questions")
    op.drop_index(op.f("ix_quiz_questions_lesson_id"), table_name="quiz_questions")
    op.drop_table("quiz_questions")
    op.drop_index(op.f("ix_lesson_steps_validation_status"), table_name="lesson_steps")
    op.drop_index(op.f("ix_lesson_steps_lesson_id"), table_name="lesson_steps")
    op.drop_table("lesson_steps")
    op.drop_index(op.f("ix_lessons_validation_status"), table_name="lessons")
    op.drop_index(op.f("ix_lessons_slug"), table_name="lessons")
    op.drop_index(op.f("ix_lessons_level_order"), table_name="lessons")
    op.drop_table("lessons")

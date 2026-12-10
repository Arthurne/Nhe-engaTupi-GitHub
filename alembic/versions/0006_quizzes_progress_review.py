"""Tabelas e colunas para banco de respostas de quizzes, revisões e histórico (US02/US05/US06).

Revision ID: 0006_quizzes_progress_review
Revises: 0005_learning_culture_audio
Create Date: 2026-11-30 13:20:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_quizzes_progress_review"
down_revision: str | Sequence[str] | None = "0005_learning_culture_audio"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("quiz_attempts") as batch_op:
        batch_op.add_column(
            sa.Column("attempt_number", sa.Integer(), nullable=False, server_default="1")
        )
        batch_op.add_column(
            sa.Column(
                "status",
                sa.Enum(
                    "in_progress",
                    "completed",
                    name="quiz_attempt_status_enum",
                    native_enum=False,
                ),
                nullable=False,
                server_default="completed",
            )
        )
        batch_op.add_column(
            sa.Column("score_percent", sa.Integer(), nullable=False, server_default="0")
        )
        batch_op.alter_column(
            "completed_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=True,
        )

    op.create_table(
        "quiz_answer_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("attempt_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("selected_option_id", sa.Uuid(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["attempt_id"],
            ["quiz_attempts.id"],
            name=op.f("fk_quiz_answer_records_attempt_id_quiz_attempts"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["quiz_questions.id"],
            name=op.f("fk_quiz_answer_records_question_id_quiz_questions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["selected_option_id"],
            ["quiz_options.id"],
            name=op.f("fk_quiz_answer_records_selected_option_id_quiz_options"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quiz_answer_records")),
        sa.UniqueConstraint(
            "attempt_id",
            "question_id",
            name=op.f("uq_quiz_answer_attempt_question"),
        ),
    )
    op.create_index(
        op.f("ix_quiz_answer_records_attempt_id"),
        "quiz_answer_records",
        ["attempt_id"],
    )
    op.create_index(
        op.f("ix_quiz_answer_records_question_id"),
        "quiz_answer_records",
        ["question_id"],
    )

    op.create_table(
        "user_content_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "target_type",
            sa.Enum(
                "lesson",
                "vocabulary_word",
                name="review_target_type_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("target_id", sa.Uuid(), nullable=False),
        sa.Column("review_count", sa.Integer(), nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_content_reviews_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_content_reviews")),
        sa.UniqueConstraint(
            "user_id",
            "target_type",
            "target_id",
            name=op.f("uq_user_content_reviews_target"),
        ),
    )
    op.create_index(
        op.f("ix_user_content_reviews_target_id"),
        "user_content_reviews",
        ["target_id"],
    )
    op.create_index(
        op.f("ix_user_content_reviews_user_id"),
        "user_content_reviews",
        ["user_id"],
    )

    op.create_table(
        "user_activity_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=60), nullable=False),
        sa.Column("lesson_id", sa.Uuid(), nullable=True),
        sa.Column("description", sa.String(length=300), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lessons.id"],
            name=op.f("fk_user_activity_events_lesson_id_lessons"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_activity_events_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_activity_events")),
    )
    op.create_index(
        op.f("ix_user_activity_events_event_type"),
        "user_activity_events",
        ["event_type"],
    )
    op.create_index(
        op.f("ix_user_activity_events_occurred_at"),
        "user_activity_events",
        ["occurred_at"],
    )
    op.create_index(
        op.f("ix_user_activity_events_user_id"),
        "user_activity_events",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_user_activity_events_user_id"), table_name="user_activity_events")
    op.drop_index(op.f("ix_user_activity_events_occurred_at"), table_name="user_activity_events")
    op.drop_index(op.f("ix_user_activity_events_event_type"), table_name="user_activity_events")
    op.drop_table("user_activity_events")

    op.drop_index(op.f("ix_user_content_reviews_user_id"), table_name="user_content_reviews")
    op.drop_index(op.f("ix_user_content_reviews_target_id"), table_name="user_content_reviews")
    op.drop_table("user_content_reviews")

    op.drop_index(op.f("ix_quiz_answer_records_question_id"), table_name="quiz_answer_records")
    op.drop_index(op.f("ix_quiz_answer_records_attempt_id"), table_name="quiz_answer_records")
    op.drop_table("quiz_answer_records")

    with op.batch_alter_table("quiz_attempts") as batch_op:
        batch_op.alter_column(
            "completed_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
        )
        batch_op.drop_column("score_percent")
        batch_op.drop_column("status")
        batch_op.drop_column("attempt_number")

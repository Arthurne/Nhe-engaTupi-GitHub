"""Tabelas de áudios, artigos histórico-culturais e progresso de lições (US01/US03/US04).

Revision ID: 0005_learning_culture_audio
Revises: 0004_foundation_entities
Create Date: 2026-11-30 13:15:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_learning_culture_audio"
down_revision: str | Sequence[str] | None = "0004_foundation_entities"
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
        "audio_assets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column("mime_type", sa.String(length=80), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("transcript_tupi", sa.String(length=300), nullable=False),
        sa.Column("speaker_or_source", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.CheckConstraint(
            "duration_ms IS NULL OR duration_ms >= 0",
            name=op.f("ck_audio_assets_duration_non_negative"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audio_assets")),
    )
    op.create_index(
        op.f("ix_audio_assets_validation_status"),
        "audio_assets",
        ["validation_status"],
        unique=False,
    )

    op.create_table(
        "cultural_articles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("cultural_region_or_people", sa.String(length=200), nullable=True),
        sa.Column("references_list", sa.Text(), nullable=True),
        sa.Column("lesson_id", sa.Uuid(), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lessons.id"],
            name=op.f("fk_cultural_articles_lesson_id_lessons"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["content_sources.id"],
            name=op.f("fk_cultural_articles_source_id_content_sources"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cultural_articles")),
    )
    op.create_index(op.f("ix_cultural_articles_lesson_id"), "cultural_articles", ["lesson_id"])
    op.create_index(op.f("ix_cultural_articles_slug"), "cultural_articles", ["slug"], unique=True)
    op.create_index(op.f("ix_cultural_articles_source_id"), "cultural_articles", ["source_id"])
    op.create_index(
        op.f("ix_cultural_articles_validation_status"),
        "cultural_articles",
        ["validation_status"],
    )

    op.create_table(
        "user_lesson_progress",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("lesson_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "in_progress",
                "completed",
                name="lesson_progress_status_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("last_step_order", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lessons.id"],
            name=op.f("fk_user_lesson_progress_lesson_id_lessons"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_lesson_progress_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_lesson_progress")),
        sa.UniqueConstraint(
            "user_id",
            "lesson_id",
            name=op.f("uq_user_lesson_progress_user_lesson"),
        ),
    )
    op.create_index(
        op.f("ix_user_lesson_progress_lesson_id"),
        "user_lesson_progress",
        ["lesson_id"],
    )
    op.create_index(
        op.f("ix_user_lesson_progress_user_id"),
        "user_lesson_progress",
        ["user_id"],
    )

    with op.batch_alter_table("lesson_steps") as batch_op:
        batch_op.add_column(sa.Column("audio_id", sa.Uuid(), nullable=True))
        batch_op.create_index(op.f("ix_lesson_steps_audio_id"), ["audio_id"], unique=False)
        batch_op.create_foreign_key(
            op.f("fk_lesson_steps_audio_id_audio_assets"),
            "audio_assets",
            ["audio_id"],
            ["id"],
            ondelete="SET NULL",
        )

    with op.batch_alter_table("vocabulary_words") as batch_op:
        batch_op.add_column(sa.Column("audio_id", sa.Uuid(), nullable=True))
        batch_op.create_index(op.f("ix_vocabulary_words_audio_id"), ["audio_id"], unique=False)
        batch_op.create_foreign_key(
            op.f("fk_vocabulary_words_audio_id_audio_assets"),
            "audio_assets",
            ["audio_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("vocabulary_words") as batch_op:
        batch_op.drop_constraint(
            op.f("fk_vocabulary_words_audio_id_audio_assets"),
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_vocabulary_words_audio_id"))
        batch_op.drop_column("audio_id")

    with op.batch_alter_table("lesson_steps") as batch_op:
        batch_op.drop_constraint(
            op.f("fk_lesson_steps_audio_id_audio_assets"),
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_lesson_steps_audio_id"))
        batch_op.drop_column("audio_id")

    op.drop_index(op.f("ix_user_lesson_progress_user_id"), table_name="user_lesson_progress")
    op.drop_index(op.f("ix_user_lesson_progress_lesson_id"), table_name="user_lesson_progress")
    op.drop_table("user_lesson_progress")

    op.drop_index(op.f("ix_cultural_articles_validation_status"), table_name="cultural_articles")
    op.drop_index(op.f("ix_cultural_articles_source_id"), table_name="cultural_articles")
    op.drop_index(op.f("ix_cultural_articles_slug"), table_name="cultural_articles")
    op.drop_index(op.f("ix_cultural_articles_lesson_id"), table_name="cultural_articles")
    op.drop_table("cultural_articles")

    op.drop_index(op.f("ix_audio_assets_validation_status"), table_name="audio_assets")
    op.drop_table("audio_assets")

"""Entidades da fundação: ContentSource, ContentValidation, LearningModule e VocabularyWord.

Revision ID: 0004_foundation_entities
Revises: 0003_learning_and_quizzes
Create Date: 2026-11-30 13:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_foundation_entities"
down_revision: str | Sequence[str] | None = "0003_learning_and_quizzes"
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
        "content_sources",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("author_or_institution", sa.String(length=200), nullable=False),
        sa.Column("publication_year", sa.Integer(), nullable=True),
        sa.Column("source_type", sa.String(length=60), nullable=False),
        sa.Column("reference_url", sa.String(length=500), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_verified_source", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "publication_year IS NULL OR (publication_year >= 1500 AND publication_year <= 2100)",
            name=op.f("ck_content_sources_publication_year_range"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_sources")),
    )
    op.create_index(op.f("ix_content_sources_code"), "content_sources", ["code"], unique=True)

    op.create_table(
        "content_validations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "content_type",
            sa.Enum(
                "lesson",
                "quiz_question",
                "cultural_article",
                "audio_asset",
                "dictionary_entry",
                "everyday_phrase",
                "other",
                name="validation_content_type_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("content_id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "rascunho",
                "pendente_validacao",
                "validado",
                "rejeitado",
                "arquivado",
                name="validation_record_status_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("validator_user_id", sa.Uuid(), nullable=True),
        sa.Column("validator_name", sa.String(length=150), nullable=True),
        sa.Column("validation_notes", sa.Text(), nullable=True),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_demo_data", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["content_sources.id"],
            name=op.f("fk_content_validations_source_id_content_sources"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["validator_user_id"],
            ["users.id"],
            name=op.f("fk_content_validations_validator_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_validations")),
        sa.UniqueConstraint(
            "content_type",
            "content_id",
            name=op.f("uq_content_validations_target"),
        ),
    )
    op.create_index(
        op.f("ix_content_validations_content_id"),
        "content_validations",
        ["content_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_content_validations_content_type"),
        "content_validations",
        ["content_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_content_validations_source_id"),
        "content_validations",
        ["source_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_content_validations_status"),
        "content_validations",
        ["status"],
        unique=False,
    )

    op.create_table(
        "learning_modules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.CheckConstraint(
            "display_order >= 1",
            name=op.f("ck_learning_modules_display_order_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["content_sources.id"],
            name=op.f("fk_learning_modules_source_id_content_sources"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_learning_modules")),
    )
    op.create_index(
        op.f("ix_learning_modules_display_order"),
        "learning_modules",
        ["display_order"],
        unique=False,
    )
    op.create_index(op.f("ix_learning_modules_slug"), "learning_modules", ["slug"], unique=True)
    op.create_index(
        op.f("ix_learning_modules_source_id"),
        "learning_modules",
        ["source_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_learning_modules_validation_status"),
        "learning_modules",
        ["validation_status"],
        unique=False,
    )

    with op.batch_alter_table("lessons") as batch_op:
        batch_op.add_column(sa.Column("module_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("source_id", sa.Uuid(), nullable=True))
        batch_op.create_index(op.f("ix_lessons_module_id"), ["module_id"], unique=False)
        batch_op.create_index(op.f("ix_lessons_source_id"), ["source_id"], unique=False)
        batch_op.create_foreign_key(
            op.f("fk_lessons_module_id_learning_modules"),
            "learning_modules",
            ["module_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            op.f("fk_lessons_source_id_content_sources"),
            "content_sources",
            ["source_id"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_table(
        "vocabulary_words",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("lesson_id", sa.Uuid(), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("word_tupi", sa.String(length=200), nullable=False),
        sa.Column("normalized_word", sa.String(length=200), nullable=False),
        sa.Column("translation_pt", sa.String(length=300), nullable=False),
        sa.Column("grammatical_note", sa.String(length=150), nullable=True),
        sa.Column("example_phrase", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lessons.id"],
            name=op.f("fk_vocabulary_words_lesson_id_lessons"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["content_sources.id"],
            name=op.f("fk_vocabulary_words_source_id_content_sources"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vocabulary_words")),
    )
    op.create_index(
        op.f("ix_vocabulary_words_lesson_id"),
        "vocabulary_words",
        ["lesson_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_vocabulary_words_normalized_word"),
        "vocabulary_words",
        ["normalized_word"],
        unique=False,
    )
    op.create_index(
        op.f("ix_vocabulary_words_source_id"),
        "vocabulary_words",
        ["source_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_vocabulary_words_validation_status"),
        "vocabulary_words",
        ["validation_status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_vocabulary_words_word_tupi"),
        "vocabulary_words",
        ["word_tupi"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_vocabulary_words_word_tupi"), table_name="vocabulary_words")
    op.drop_index(op.f("ix_vocabulary_words_validation_status"), table_name="vocabulary_words")
    op.drop_index(op.f("ix_vocabulary_words_source_id"), table_name="vocabulary_words")
    op.drop_index(op.f("ix_vocabulary_words_normalized_word"), table_name="vocabulary_words")
    op.drop_index(op.f("ix_vocabulary_words_lesson_id"), table_name="vocabulary_words")
    op.drop_table("vocabulary_words")

    with op.batch_alter_table("lessons") as batch_op:
        batch_op.drop_constraint(op.f("fk_lessons_source_id_content_sources"), type_="foreignkey")
        batch_op.drop_constraint(op.f("fk_lessons_module_id_learning_modules"), type_="foreignkey")
        batch_op.drop_index(op.f("ix_lessons_source_id"))
        batch_op.drop_index(op.f("ix_lessons_module_id"))
        batch_op.drop_column("source_id")
        batch_op.drop_column("module_id")

    op.drop_index(op.f("ix_learning_modules_validation_status"), table_name="learning_modules")
    op.drop_index(op.f("ix_learning_modules_source_id"), table_name="learning_modules")
    op.drop_index(op.f("ix_learning_modules_slug"), table_name="learning_modules")
    op.drop_index(op.f("ix_learning_modules_display_order"), table_name="learning_modules")
    op.drop_table("learning_modules")

    op.drop_index(op.f("ix_content_validations_status"), table_name="content_validations")
    op.drop_index(op.f("ix_content_validations_source_id"), table_name="content_validations")
    op.drop_index(op.f("ix_content_validations_content_type"), table_name="content_validations")
    op.drop_index(op.f("ix_content_validations_content_id"), table_name="content_validations")
    op.drop_table("content_validations")

    op.drop_index(op.f("ix_content_sources_code"), table_name="content_sources")
    op.drop_table("content_sources")

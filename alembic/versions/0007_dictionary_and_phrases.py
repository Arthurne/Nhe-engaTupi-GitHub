"""Tabelas do dicionário Tupi-Português, frases cotidianas e histórico (US09/US11).

Revision ID: 0007_dictionary_and_phrases
Revises: 0006_quizzes_progress_review
Create Date: 2026-11-30 13:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_dictionary_and_phrases"
down_revision: str | Sequence[str] | None = "0006_quizzes_progress_review"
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
        "dictionary_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("term_tupi", sa.String(length=200), nullable=False),
        sa.Column("normalized_term", sa.String(length=200), nullable=False),
        sa.Column("meaning_pt", sa.String(length=400), nullable=False),
        sa.Column("normalized_meaning", sa.String(length=400), nullable=False),
        sa.Column("grammatical_class", sa.String(length=80), nullable=True),
        sa.Column("example_usage", sa.Text(), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("audio_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.ForeignKeyConstraint(
            ["audio_id"],
            ["audio_assets.id"],
            name=op.f("fk_dictionary_entries_audio_id_audio_assets"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["content_sources.id"],
            name=op.f("fk_dictionary_entries_source_id_content_sources"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dictionary_entries")),
    )
    op.create_index(op.f("ix_dictionary_entries_audio_id"), "dictionary_entries", ["audio_id"])
    op.create_index(
        op.f("ix_dictionary_entries_normalized_meaning"),
        "dictionary_entries",
        ["normalized_meaning"],
    )
    op.create_index(
        op.f("ix_dictionary_entries_normalized_term"),
        "dictionary_entries",
        ["normalized_term"],
    )
    op.create_index(op.f("ix_dictionary_entries_source_id"), "dictionary_entries", ["source_id"])
    op.create_index(op.f("ix_dictionary_entries_term_tupi"), "dictionary_entries", ["term_tupi"])
    op.create_index(
        op.f("ix_dictionary_entries_validation_status"),
        "dictionary_entries",
        ["validation_status"],
    )

    op.create_table(
        "everyday_phrases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("phrase_tupi", sa.Text(), nullable=False),
        sa.Column("translation_pt", sa.Text(), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("audio_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *_provenance_columns(),
        sa.ForeignKeyConstraint(
            ["audio_id"],
            ["audio_assets.id"],
            name=op.f("fk_everyday_phrases_audio_id_audio_assets"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["content_sources.id"],
            name=op.f("fk_everyday_phrases_source_id_content_sources"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_everyday_phrases")),
    )
    op.create_index(op.f("ix_everyday_phrases_audio_id"), "everyday_phrases", ["audio_id"])
    op.create_index(op.f("ix_everyday_phrases_category"), "everyday_phrases", ["category"])
    op.create_index(op.f("ix_everyday_phrases_source_id"), "everyday_phrases", ["source_id"])
    op.create_index(
        op.f("ix_everyday_phrases_validation_status"),
        "everyday_phrases",
        ["validation_status"],
    )

    op.create_table(
        "dictionary_search_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("query_text", sa.String(length=120), nullable=False),
        sa.Column("searched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_dictionary_search_history_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dictionary_search_history")),
    )
    op.create_index(
        op.f("ix_dictionary_search_history_searched_at"),
        "dictionary_search_history",
        ["searched_at"],
    )
    op.create_index(
        op.f("ix_dictionary_search_history_user_id"),
        "dictionary_search_history",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_dictionary_search_history_user_id"),
        table_name="dictionary_search_history",
    )
    op.drop_index(
        op.f("ix_dictionary_search_history_searched_at"),
        table_name="dictionary_search_history",
    )
    op.drop_table("dictionary_search_history")

    op.drop_index(op.f("ix_everyday_phrases_validation_status"), table_name="everyday_phrases")
    op.drop_index(op.f("ix_everyday_phrases_source_id"), table_name="everyday_phrases")
    op.drop_index(op.f("ix_everyday_phrases_category"), table_name="everyday_phrases")
    op.drop_index(op.f("ix_everyday_phrases_audio_id"), table_name="everyday_phrases")
    op.drop_table("everyday_phrases")

    op.drop_index(
        op.f("ix_dictionary_entries_validation_status"),
        table_name="dictionary_entries",
    )
    op.drop_index(op.f("ix_dictionary_entries_term_tupi"), table_name="dictionary_entries")
    op.drop_index(op.f("ix_dictionary_entries_source_id"), table_name="dictionary_entries")
    op.drop_index(
        op.f("ix_dictionary_entries_normalized_term"),
        table_name="dictionary_entries",
    )
    op.drop_index(
        op.f("ix_dictionary_entries_normalized_meaning"),
        table_name="dictionary_entries",
    )
    op.drop_index(op.f("ix_dictionary_entries_audio_id"), table_name="dictionary_entries")
    op.drop_table("dictionary_entries")

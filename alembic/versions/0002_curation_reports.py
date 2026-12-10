"""Tabelas de sinalização de conteúdo (UE13) e auditoria editorial (5 estados).

Revision ID: 0002_curation_reports
Revises: 0001_initial_auth
Create Date: 2026-11-30 12:40:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_curation_reports"
down_revision: str | Sequence[str] | None = "0001_initial_auth"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "content_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "target_type",
            sa.Enum(
                "lesson",
                "quiz_question",
                "cultural_article",
                "audio_asset",
                "dictionary_entry",
                "everyday_phrase",
                "other",
                name="report_target_type_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("target_reference", sa.String(length=200), nullable=False),
        sa.Column("reporter_user_id", sa.Uuid(), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "open",
                "reviewing",
                "resolved",
                "dismissed",
                name="report_status_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("reviewed_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["reporter_user_id"],
            ["users.id"],
            name=op.f("fk_content_reports_reporter_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by_user_id"],
            ["users.id"],
            name=op.f("fk_content_reports_reviewed_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_reports")),
    )
    op.create_index(
        op.f("ix_content_reports_status"),
        "content_reports",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_content_reports_target_type"),
        "content_reports",
        ["target_type"],
        unique=False,
    )

    op.create_table(
        "curation_audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "target_type",
            sa.Enum(
                "lesson",
                "quiz_question",
                "cultural_article",
                "audio_asset",
                "dictionary_entry",
                "everyday_phrase",
                "other",
                name="audit_target_type_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("target_reference", sa.String(length=200), nullable=False),
        sa.Column(
            "from_status",
            sa.Enum(
                "rascunho",
                "pendente_validacao",
                "validado",
                "rejeitado",
                "arquivado",
                name="audit_from_status_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "to_status",
            sa.Enum(
                "rascunho",
                "pendente_validacao",
                "validado",
                "rejeitado",
                "arquivado",
                name="audit_to_status_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name=op.f("fk_curation_audit_logs_actor_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_curation_audit_logs")),
    )
    op.create_index(
        op.f("ix_curation_audit_logs_target_reference"),
        "curation_audit_logs",
        ["target_reference"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_curation_audit_logs_target_reference"), table_name="curation_audit_logs")
    op.drop_table("curation_audit_logs")
    op.drop_index(op.f("ix_content_reports_target_type"), table_name="content_reports")
    op.drop_index(op.f("ix_content_reports_status"), table_name="content_reports")
    op.drop_table("content_reports")

"""Tabelas de estudo offline (US07), metas/pontos (US08) e planos Premium (US10).

Revision ID: 0008_offline_gamification_premium
Revises: 0007_dictionary_and_phrases
Create Date: 2026-11-30 13:40:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_offline_gamification_premium"
down_revision: str | Sequence[str] | None = "0007_dictionary_and_phrases"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "study_goal_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("total_points", sa.Integer(), nullable=False),
        sa.Column("daily_lesson_goal", sa.Integer(), nullable=False),
        sa.Column("daily_points_goal", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "daily_lesson_goal >= 1 AND daily_lesson_goal <= 10",
            name="daily_lesson_goal_range",
        ),
        sa.CheckConstraint(
            "daily_points_goal >= 10 AND daily_points_goal <= 200",
            name="daily_points_goal_range",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(
        op.f("ix_study_goal_profiles_user_id"),
        "study_goal_profiles",
        ["user_id"],
        unique=True,
    )

    op.create_table(
        "point_transactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("source_type", sa.String(length=60), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=250), nullable=False),
        sa.Column("awarded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "source_type",
            "source_id",
            name="uq_point_transaction_idempotent",
        ),
    )
    op.create_index(
        op.f("ix_point_transactions_user_id"),
        "point_transactions",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_point_transactions_awarded_at"),
        "point_transactions",
        ["awarded_at"],
        unique=False,
    )

    op.create_table(
        "subscription_plans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("price_display", sa.String(length=200), nullable=False),
        sa.Column("billing_period_label", sa.String(length=120), nullable=False),
        sa.Column("conditions_text", sa.Text(), nullable=False),
        sa.Column("benefits_text", sa.Text(), nullable=False),
        sa.Column("is_premium_tier", sa.Boolean(), nullable=False),
        sa.Column("is_demo_pricing", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index(
        op.f("ix_subscription_plans_code"),
        "subscription_plans",
        ["code"],
        unique=True,
    )

    op.create_table(
        "user_subscriptions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "active",
                "canceled",
                name="subscription_status_enum",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("confirmed_terms", sa.Boolean(), nullable=False),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("canceled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["subscription_plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(
        op.f("ix_user_subscriptions_user_id"),
        "user_subscriptions",
        ["user_id"],
        unique=True,
    )

    op.create_table(
        "offline_package_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("lesson_id", sa.Uuid(), nullable=False),
        sa.Column("content_version", sa.String(length=32), nullable=False),
        sa.Column("package_size_bytes", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("downloaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("package_size_bytes >= 0", name="offline_package_size_non_negative"),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "lesson_id", name="uq_offline_package_user_lesson"),
    )
    op.create_index(
        op.f("ix_offline_package_logs_is_active"),
        "offline_package_logs",
        ["is_active"],
        unique=False,
    )
    op.create_index(
        op.f("ix_offline_package_logs_lesson_id"),
        "offline_package_logs",
        ["lesson_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_offline_package_logs_user_id"),
        "offline_package_logs",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_offline_package_logs_user_id"), table_name="offline_package_logs")
    op.drop_index(op.f("ix_offline_package_logs_lesson_id"), table_name="offline_package_logs")
    op.drop_index(op.f("ix_offline_package_logs_is_active"), table_name="offline_package_logs")
    op.drop_table("offline_package_logs")

    op.drop_index(op.f("ix_user_subscriptions_user_id"), table_name="user_subscriptions")
    op.drop_table("user_subscriptions")

    op.drop_index(op.f("ix_subscription_plans_code"), table_name="subscription_plans")
    op.drop_table("subscription_plans")

    op.drop_index(op.f("ix_point_transactions_awarded_at"), table_name="point_transactions")
    op.drop_index(op.f("ix_point_transactions_user_id"), table_name="point_transactions")
    op.drop_table("point_transactions")

    op.drop_index(op.f("ix_study_goal_profiles_user_id"), table_name="study_goal_profiles")
    op.drop_table("study_goal_profiles")

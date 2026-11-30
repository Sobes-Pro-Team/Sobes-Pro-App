"""add test rating ledger and user aggregates

Revision ID: 0003_test_ratings
Revises: 0002_auth
Create Date: 2026-11-30

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0003_test_ratings"
down_revision: Union[str, None] = "0002_auth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "rating_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("attempt_id", sa.Uuid(), nullable=False),
        sa.Column("language_id", sa.Uuid(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("correct_points", sa.Integer(), nullable=False),
        sa.Column("completion_bonus", sa.Integer(), nullable=False),
        sa.Column("daily_bonus", sa.Integer(), nullable=False),
        sa.Column("streak_multiplier_bp", sa.Integer(), nullable=False),
        sa.Column("streak_days", sa.Integer(), nullable=False),
        sa.Column("correct_count", sa.Integer(), nullable=False),
        sa.Column("total_count", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_rating_events_user_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["attempt_id"],
            ["test_attempts.id"],
            name="fk_rating_events_attempt_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["language_id"],
            ["test_languages.id"],
            name="fk_rating_events_language_id",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", name="uq_rating_events_attempt_id"),
    )
    op.create_index(
        "ix_rating_events_user_id", "rating_events", ["user_id"], unique=False
    )
    op.create_index(
        "ix_rating_events_user_created",
        "rating_events",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_rating_events_created", "rating_events", ["created_at"], unique=False
    )

    op.create_table(
        "user_ratings",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("total_points", sa.Integer(), nullable=False),
        sa.Column("tests_completed", sa.Integer(), nullable=False),
        sa.Column("correct_answers", sa.Integer(), nullable=False),
        sa.Column("best_accuracy", sa.Integer(), nullable=False),
        sa.Column("current_streak", sa.Integer(), nullable=False),
        sa.Column("longest_streak", sa.Integer(), nullable=False),
        sa.Column("last_played_on", sa.Date(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_ratings_user_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_index(
        "ix_user_ratings_total_points",
        "user_ratings",
        ["total_points"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_user_ratings_total_points", table_name="user_ratings")
    op.drop_table("user_ratings")
    op.drop_index("ix_rating_events_created", table_name="rating_events")
    op.drop_index(
        "ix_rating_events_user_created", table_name="rating_events"
    )
    op.drop_index("ix_rating_events_user_id", table_name="rating_events")
    op.drop_table("rating_events")

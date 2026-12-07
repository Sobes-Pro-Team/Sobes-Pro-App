"""add auth lifecycle and consent fields

Revision ID: 0007_auth_lifecycle
Revises: 0006_pro_interest
Create Date: 2026-12-08

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0007_auth_lifecycle"
down_revision: Union[str, None] = "0006_pro_interest"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "auth_identities",
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("users", sa.Column("consent_version", sa.String(length=32), nullable=True))
    op.add_column("users", sa.Column("consent_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "email_action_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_email_action_tokens_user_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash", name="uq_email_action_tokens_token_hash"),
    )
    op.create_index(
        "ix_email_action_tokens_user_id",
        "email_action_tokens",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_email_action_tokens_user_purpose",
        "email_action_tokens",
        ["user_id", "purpose"],
        unique=False,
    )
    op.create_index(
        "ix_email_action_tokens_purpose",
        "email_action_tokens",
        ["purpose"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_email_action_tokens_purpose", table_name="email_action_tokens")
    op.drop_index("ix_email_action_tokens_user_purpose", table_name="email_action_tokens")
    op.drop_index("ix_email_action_tokens_user_id", table_name="email_action_tokens")
    op.drop_table("email_action_tokens")
    op.drop_column("users", "consent_at")
    op.drop_column("users", "consent_version")
    op.drop_column("auth_identities", "email_verified_at")

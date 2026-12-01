"""add pro interest fake door

Revision ID: 0006_pro_interest
Revises: 0005_password_auth
Create Date: 2026-12-01

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0006_pro_interest"
down_revision: Union[str, None] = "0005_password_auth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pro_interest",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "campaign", sa.String(length=32), nullable=False, server_default="pro"
        ),
        sa.Column("clicks", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "first_clicked_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "last_clicked_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "last_source",
            sa.String(length=32),
            nullable=False,
            server_default="profile_card",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_pro_interest_user_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "campaign", name="uq_pro_interest_user_campaign"
        ),
    )
    op.create_index(
        "ix_pro_interest_user_id", "pro_interest", ["user_id"], unique=False
    )
    op.create_index(
        "ix_pro_interest_campaign_last",
        "pro_interest",
        ["campaign", "last_clicked_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_pro_interest_campaign_last", table_name="pro_interest")
    op.drop_index("ix_pro_interest_user_id", table_name="pro_interest")
    op.drop_table("pro_interest")

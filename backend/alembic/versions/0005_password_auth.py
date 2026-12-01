"""add password hash for email authentication

Revision ID: 0005_password_auth
Revises: 0004_rating_leagues
Create Date: 2026-12-01

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0005_password_auth"
down_revision: Union[str, None] = "0004_rating_leagues"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "auth_identities",
        sa.Column("password_hash", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("auth_identities", "password_hash")

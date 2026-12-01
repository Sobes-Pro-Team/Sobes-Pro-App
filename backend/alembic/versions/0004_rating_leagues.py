"""weekly leagues and rating event sources

Revision ID: 0004_rating_leagues
Revises: 0003_test_ratings
Create Date: 2026-12-01

"""
from datetime import date, datetime, timedelta, timezone
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0004_rating_leagues"
down_revision: Union[str, None] = "0003_test_ratings"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

MINSK = timezone(timedelta(hours=3))
DIFFICULTIES = ("easy", "easy", "medium", "medium", "hard")


def _week_start(value: datetime | str | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    local = value.astimezone(MINSK)
    return local.date() - timedelta(days=local.weekday())


def _backfill_test_sets(bind) -> None:
    test_sets = sa.Table("test_sets", sa.MetaData(), autoload_with=bind)
    rows = bind.execute(
        sa.select(
            test_sets.c.id,
            test_sets.c.language_id,
            test_sets.c.position,
        ).order_by(test_sets.c.language_id, test_sets.c.position)
    ).mappings()
    seen: dict = {}
    for row in rows:
        index = seen.get(row["language_id"], 0)
        seen[row["language_id"]] = index + 1
        difficulty = DIFFICULTIES[min(index, len(DIFFICULTIES) - 1)]
        bind.execute(
            test_sets.update()
            .where(test_sets.c.id == row["id"])
            .values(difficulty=difficulty)
        )


def _backfill_events(bind) -> None:
    events = sa.Table("rating_events", sa.MetaData(), autoload_with=bind)
    attempts = sa.Table("test_attempts", sa.MetaData(), autoload_with=bind)
    attempt_sets = {
        row["id"]: row["test_set_id"]
        for row in bind.execute(
            sa.select(attempts.c.id, attempts.c.test_set_id)
        ).mappings()
    }
    for row in bind.execute(
        sa.select(
            events.c.id,
            events.c.attempt_id,
            events.c.created_at,
        )
    ).mappings():
        values: dict = {"week_start": _week_start(row["created_at"])}
        if row["attempt_id"] is not None:
            values["test_set_id"] = attempt_sets.get(row["attempt_id"])
        bind.execute(
            events.update().where(events.c.id == row["id"]).values(**values)
        )


def upgrade() -> None:
    op.add_column(
        "test_sets",
        sa.Column(
            "difficulty",
            sa.String(length=16),
            nullable=False,
            server_default="easy",
        ),
    )

    with op.batch_alter_table("rating_events") as batch:
        batch.alter_column("attempt_id", existing_type=sa.Uuid(), nullable=True)
        batch.alter_column("language_id", existing_type=sa.Uuid(), nullable=True)
        batch.add_column(sa.Column("test_set_id", sa.Uuid(), nullable=True))
        batch.add_column(
            sa.Column(
                "source",
                sa.String(length=16),
                nullable=False,
                server_default="test",
            )
        )
        batch.add_column(sa.Column("dedupe_key", sa.String(length=160), nullable=True))
        batch.add_column(sa.Column("week_start", sa.Date(), nullable=True))
        batch.add_column(
            sa.Column(
                "difficulty_bp",
                sa.Integer(),
                nullable=False,
                server_default="100",
            )
        )
        batch.add_column(
            sa.Column(
                "repeat_multiplier_bp",
                sa.Integer(),
                nullable=False,
                server_default="100",
            )
        )
        batch.add_column(
            sa.Column(
                "daily_cap_bp",
                sa.Integer(),
                nullable=False,
                server_default="100",
            )
        )
        batch.create_foreign_key(
            "fk_rating_events_test_set_id",
            "test_sets",
            ["test_set_id"],
            ["id"],
        )
        batch.create_unique_constraint(
            "uq_rating_events_dedupe_key", ["dedupe_key"]
        )

    op.create_index(
        "ix_rating_events_week_user",
        "rating_events",
        ["week_start", "user_id"],
        unique=False,
    )
    op.create_index(
        "ix_rating_events_test_set",
        "rating_events",
        ["test_set_id"],
        unique=False,
    )

    op.create_table(
        "user_league_state",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "league", sa.String(length=16), nullable=False, server_default="bronze"
        ),
        sa.Column(
            "opt_out", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column("last_outcome", sa.String(length=16), nullable=True),
        sa.Column("last_outcome_week", sa.Date(), nullable=True),
        sa.Column(
            "last_week_points", sa.Integer(), nullable=False, server_default="0"
        ),
        sa.Column("last_week_rank", sa.Integer(), nullable=True),
        sa.Column("intro_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_league_state_user_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "league_groups",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("league", sa.String(length=16), nullable=False),
        sa.Column("slot", sa.Integer(), nullable=False),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "week_start", "league", "slot", name="uq_league_groups_week_slot"
        ),
    )
    op.create_index(
        "ix_league_groups_week_league",
        "league_groups",
        ["week_start", "league"],
        unique=False,
    )

    op.create_table(
        "league_members",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("final_rank", sa.Integer(), nullable=True),
        sa.Column("outcome", sa.String(length=16), nullable=True),
        sa.Column(
            "joined_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["group_id"],
            ["league_groups.id"],
            name="fk_league_members_group_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_league_members_user_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "group_id", "user_id", name="uq_league_members_group_user"
        ),
        sa.UniqueConstraint(
            "user_id", "week_start", name="uq_league_members_user_week"
        ),
    )
    op.create_index(
        "ix_league_members_group_points",
        "league_members",
        ["group_id", "points"],
        unique=False,
    )

    bind = op.get_bind()
    _backfill_test_sets(bind)
    _backfill_events(bind)


def downgrade() -> None:
    op.drop_index("ix_league_members_group_points", table_name="league_members")
    op.drop_table("league_members")
    op.drop_index("ix_league_groups_week_league", table_name="league_groups")
    op.drop_table("league_groups")
    op.drop_table("user_league_state")

    op.drop_index("ix_rating_events_test_set", table_name="rating_events")
    op.drop_index("ix_rating_events_week_user", table_name="rating_events")

    bind = op.get_bind()
    events = sa.Table("rating_events", sa.MetaData(), autoload_with=bind)
    bind.execute(sa.delete(events).where(events.c.attempt_id.is_(None)))

    with op.batch_alter_table("rating_events") as batch:
        batch.drop_constraint("uq_rating_events_dedupe_key", type_="unique")
        batch.drop_constraint("fk_rating_events_test_set_id", type_="foreignkey")
        batch.drop_column("daily_cap_bp")
        batch.drop_column("repeat_multiplier_bp")
        batch.drop_column("difficulty_bp")
        batch.drop_column("week_start")
        batch.drop_column("dedupe_key")
        batch.drop_column("source")
        batch.drop_column("test_set_id")
        batch.alter_column("language_id", existing_type=sa.Uuid(), nullable=False)
        batch.alter_column("attempt_id", existing_type=sa.Uuid(), nullable=False)

    op.drop_column("test_sets", "difficulty")

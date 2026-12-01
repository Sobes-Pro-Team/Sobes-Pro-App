from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.models import Base


class RatingEvent(Base):
    """Append-only ledger of points awarded for user activity."""

    __tablename__ = "rating_events"
    __table_args__ = (
        Index("ix_rating_events_user_created", "user_id", "created_at"),
        Index("ix_rating_events_created", "created_at"),
        Index("ix_rating_events_week_user", "week_start", "user_id"),
        Index("ix_rating_events_test_set", "test_set_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    attempt_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("test_attempts.id", ondelete="CASCADE"),
        unique=True,
        nullable=True,
    )
    test_set_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("test_sets.id"),
        nullable=True,
    )
    language_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("test_languages.id"),
        nullable=True,
    )
    source: Mapped[str] = mapped_column(String(16), default="test")
    dedupe_key: Mapped[str | None] = mapped_column(
        String(160), unique=True, nullable=True
    )
    week_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    points: Mapped[int] = mapped_column(Integer)
    correct_points: Mapped[int] = mapped_column(Integer, default=0)
    completion_bonus: Mapped[int] = mapped_column(Integer, default=0)
    daily_bonus: Mapped[int] = mapped_column(Integer, default=0)
    difficulty_bp: Mapped[int] = mapped_column(Integer, default=100)
    repeat_multiplier_bp: Mapped[int] = mapped_column(Integer, default=100)
    daily_cap_bp: Mapped[int] = mapped_column(Integer, default=100)
    streak_multiplier_bp: Mapped[int] = mapped_column(Integer, default=100)
    streak_days: Mapped[int] = mapped_column(Integer, default=0)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UserRating(Base):
    """Denormalized all-time aggregates used by profile chips."""

    __tablename__ = "user_ratings"
    __table_args__ = (Index("ix_user_ratings_total_points", "total_points"),)

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    total_points: Mapped[int] = mapped_column(Integer, default=0)
    tests_completed: Mapped[int] = mapped_column(Integer, default=0)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0)
    best_accuracy: Mapped[int] = mapped_column(Integer, default=0)
    current_streak: Mapped[int] = mapped_column(Integer, default=0)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0)
    last_played_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class UserLeagueState(Base):
    """Current league, weekly intro state and league opt-out."""

    __tablename__ = "user_league_state"

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    league: Mapped[str] = mapped_column(String(16), default="bronze")
    opt_out: Mapped[bool] = mapped_column(Boolean, default=False)
    last_outcome: Mapped[str | None] = mapped_column(String(16), nullable=True)
    last_outcome_week: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_week_points: Mapped[int] = mapped_column(Integer, default=0)
    last_week_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    intro_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class LeagueGroup(Base):
    __tablename__ = "league_groups"
    __table_args__ = (
        UniqueConstraint("week_start", "league", "slot"),
        Index("ix_league_groups_week_league", "week_start", "league"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    week_start: Mapped[date] = mapped_column(Date)
    league: Mapped[str] = mapped_column(String(16))
    slot: Mapped[int] = mapped_column(Integer)
    finalized_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class LeagueMember(Base):
    __tablename__ = "league_members"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id"),
        UniqueConstraint("user_id", "week_start"),
        Index("ix_league_members_group_points", "group_id", "points"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    group_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("league_groups.id", ondelete="CASCADE"),
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
    )
    week_start: Mapped[date] = mapped_column(Date)
    points: Mapped[int] = mapped_column(Integer, default=0)
    final_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(16), nullable=True)
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

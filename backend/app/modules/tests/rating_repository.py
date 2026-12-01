from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.rating_models import RatingEvent, UserRating
from app.modules.tests.scoring import league_bounds


class RatingRepository:
    """SQL access for rating tables. No business rules live here."""

    async def get_event(
        self,
        session: AsyncSession,
        attempt_id: UUID,
    ) -> RatingEvent | None:
        return await session.scalar(
            select(RatingEvent).where(RatingEvent.attempt_id == attempt_id)
        )

    async def get_event_by_dedupe(
        self,
        session: AsyncSession,
        dedupe_key: str,
    ) -> RatingEvent | None:
        return await session.scalar(
            select(RatingEvent).where(
                RatingEvent.dedupe_key == dedupe_key
            )
        )

    async def get_rating(
        self,
        session: AsyncSession,
        user_id: UUID,
        *,
        for_update: bool = False,
    ) -> UserRating | None:
        if for_update:
            return await session.scalar(
                select(UserRating)
                .where(UserRating.user_id == user_id)
                .with_for_update()
            )
        return await session.get(UserRating, user_id)

    def add_rating(self, session: AsyncSession, user_id: UUID) -> UserRating:
        rating = UserRating(user_id=user_id)
        session.add(rating)
        return rating

    def add_event(self, session: AsyncSession, event: RatingEvent) -> None:
        session.add(event)

    async def count_events_between(
        self,
        session: AsyncSession,
        user_id: UUID,
        start: datetime,
        end: datetime,
    ) -> int:
        count = await session.scalar(
            select(func.count())
            .select_from(RatingEvent)
            .where(
                RatingEvent.user_id == user_id,
                RatingEvent.created_at >= start,
                RatingEvent.created_at < end,
            )
        )
        return int(count or 0)

    async def count_test_events_between(
        self,
        session: AsyncSession,
        user_id: UUID,
        start: datetime,
        end: datetime,
    ) -> int:
        count = await session.scalar(
            select(func.count())
            .select_from(RatingEvent)
            .where(
                RatingEvent.user_id == user_id,
                RatingEvent.source == "test",
                RatingEvent.created_at >= start,
                RatingEvent.created_at < end,
            )
        )
        return int(count or 0)

    async def has_events_before(
        self,
        session: AsyncSession,
        user_id: UUID,
        before: datetime,
    ) -> bool:
        count = await session.scalar(
            select(func.count())
            .select_from(RatingEvent)
            .where(
                RatingEvent.user_id == user_id,
                RatingEvent.created_at < before,
            )
        )
        return bool(count)

    async def sum_points_before(
        self,
        session: AsyncSession,
        user_id: UUID,
        before: datetime,
    ) -> int:
        total = await session.scalar(
            select(func.coalesce(func.sum(RatingEvent.points), 0)).where(
                RatingEvent.user_id == user_id,
                RatingEvent.created_at < before,
            )
        )
        return int(total or 0)

    async def rank_in_league(
        self,
        session: AsyncSession,
        user_id: UUID,
        points: int,
    ) -> int:
        lower, upper = league_bounds(points)
        conditions = [
            UserRating.user_id != user_id,
            UserRating.total_points > points,
            UserRating.total_points >= lower,
        ]
        if upper is not None:
            conditions.append(UserRating.total_points < upper)
        count = await session.scalar(
            select(func.count()).select_from(UserRating).where(*conditions)
        )
        return int(count or 0) + 1

    async def rank_in_league_before(
        self,
        session: AsyncSession,
        points: int,
        before: datetime,
    ) -> int:
        lower, upper = league_bounds(points)
        prior = (
            select(
                RatingEvent.user_id.label("user_id"),
                func.sum(RatingEvent.points).label("points"),
            )
            .where(RatingEvent.created_at < before)
            .group_by(RatingEvent.user_id)
            .subquery()
        )
        conditions = [prior.c.points > points, prior.c.points >= lower]
        if upper is not None:
            conditions.append(prior.c.points < upper)
        count = await session.scalar(
            select(func.count()).select_from(prior).where(*conditions)
        )
        return int(count or 0) + 1

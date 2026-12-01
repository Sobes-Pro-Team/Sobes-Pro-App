from datetime import date, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.models import User
from app.core.db.rating_models import (
    LeagueGroup,
    LeagueMember,
    RatingEvent,
    UserLeagueState,
    UserRating,
)
from app.modules.tests.scoring import GROUP_SIZE


class LeagueRepository:
    async def get_state(
        self, session: AsyncSession, user_id: UUID
    ) -> UserLeagueState | None:
        return await session.get(UserLeagueState, user_id)

    def add_state(
        self, session: AsyncSession, user_id: UUID
    ) -> UserLeagueState:
        state = UserLeagueState(user_id=user_id)
        session.add(state)
        return state

    async def get_member(
        self, session: AsyncSession, user_id: UUID, week_start: date
    ) -> LeagueMember | None:
        return await session.scalar(
            select(LeagueMember).where(
                LeagueMember.user_id == user_id,
                LeagueMember.week_start == week_start,
            )
        )

    async def get_group(
        self, session: AsyncSession, group_id: UUID
    ) -> LeagueGroup | None:
        return await session.get(LeagueGroup, group_id)

    async def find_or_create_group(
        self,
        session: AsyncSession,
        week_start: date,
        league: str,
    ) -> LeagueGroup:
        groups = (
            await session.scalars(
                select(LeagueGroup)
                .where(
                    LeagueGroup.week_start == week_start,
                    LeagueGroup.league == league,
                )
                .order_by(LeagueGroup.slot)
                .with_for_update()
            )
        ).all()
        for group in groups:
            count = await session.scalar(
                select(func.count())
                .select_from(LeagueMember)
                .where(LeagueMember.group_id == group.id)
            )
            if int(count or 0) < GROUP_SIZE:
                return group

        max_slot = await session.scalar(
            select(func.max(LeagueGroup.slot)).where(
                LeagueGroup.week_start == week_start,
                LeagueGroup.league == league,
            )
        )
        group = LeagueGroup(
            week_start=week_start,
            league=league,
            slot=int(max_slot or 0) + 1,
        )
        session.add(group)
        await session.flush()
        return group

    def add_member(
        self,
        session: AsyncSession,
        *,
        group_id: UUID,
        user_id: UUID,
        week_start: date,
        points: int,
    ) -> LeagueMember:
        member = LeagueMember(
            group_id=group_id,
            user_id=user_id,
            week_start=week_start,
            points=points,
        )
        session.add(member)
        return member

    async def list_members_with_users(
        self, session: AsyncSession, group_id: UUID
    ) -> list[tuple[LeagueMember, User]]:
        rows = await session.execute(
            select(LeagueMember, User)
            .join(User, User.id == LeagueMember.user_id)
            .where(LeagueMember.group_id == group_id)
            .order_by(
                LeagueMember.points.desc(),
                LeagueMember.joined_at.asc(),
                LeagueMember.id.asc(),
            )
        )
        return [(member, user) for member, user in rows.all()]

    async def list_members_with_totals(
        self, session: AsyncSession, group_id: UUID
    ) -> list[tuple[LeagueMember, int]]:
        rows = await session.execute(
            select(
                LeagueMember,
                func.coalesce(UserRating.total_points, 0),
            )
            .outerjoin(UserRating, UserRating.user_id == LeagueMember.user_id)
            .where(LeagueMember.group_id == group_id)
            .order_by(
                LeagueMember.points.desc(),
                func.coalesce(UserRating.total_points, 0).desc(),
                LeagueMember.joined_at.asc(),
            )
        )
        return [(member, int(total or 0)) for member, total in rows.all()]

    async def sum_week_points(
        self,
        session: AsyncSession,
        user_id: UUID,
        week_start: date,
    ) -> int:
        total = await session.scalar(
            select(func.coalesce(func.sum(RatingEvent.points), 0)).where(
                RatingEvent.user_id == user_id,
                RatingEvent.week_start == week_start,
            )
        )
        return int(total or 0)

    async def list_unfinalized_groups(
        self, session: AsyncSession, before_week: date
    ) -> list[LeagueGroup]:
        return list(
            (
                await session.scalars(
                    select(LeagueGroup)
                    .where(
                        LeagueGroup.week_start < before_week,
                        LeagueGroup.finalized_at.is_(None),
                    )
                    .order_by(LeagueGroup.week_start, LeagueGroup.league, LeagueGroup.slot)
                )
            ).all()
        )

    async def rank_in_group(
        self,
        session: AsyncSession,
        group_id: UUID,
        user_id: UUID,
        points: int,
    ) -> int:
        count = await session.scalar(
            select(func.count())
            .select_from(LeagueMember)
            .where(
                LeagueMember.group_id == group_id,
                LeagueMember.user_id != user_id,
                LeagueMember.points > points,
            )
        )
        return int(count or 0) + 1

    async def has_week_events_before(
        self,
        session: AsyncSession,
        user_id: UUID,
        week_start: date,
        before: datetime,
    ) -> bool:
        count = await session.scalar(
            select(func.count())
            .select_from(RatingEvent)
            .where(
                RatingEvent.user_id == user_id,
                RatingEvent.week_start == week_start,
                RatingEvent.created_at < before,
            )
        )
        return bool(count)

    async def rank_in_group_before(
        self,
        session: AsyncSession,
        group_id: UUID,
        week_start: date,
        user_id: UUID,
        points: int,
        before: datetime,
    ) -> int:
        prior = (
            select(
                RatingEvent.user_id.label("user_id"),
                func.sum(RatingEvent.points).label("points"),
            )
            .where(
                RatingEvent.week_start == week_start,
                RatingEvent.created_at < before,
            )
            .group_by(RatingEvent.user_id)
            .subquery()
        )
        count = await session.scalar(
            select(func.count())
            .select_from(prior)
            .join(
                LeagueMember,
                LeagueMember.user_id == prior.c.user_id,
            )
            .where(
                LeagueMember.group_id == group_id,
                LeagueMember.user_id != user_id,
                prior.c.points > points,
            )
        )
        return int(count or 0) + 1

    async def sum_points_before(
        self,
        session: AsyncSession,
        user_id: UUID,
        week_start: date,
        before: datetime,
    ) -> int:
        total = await session.scalar(
            select(func.coalesce(func.sum(RatingEvent.points), 0)).where(
                RatingEvent.user_id == user_id,
                RatingEvent.week_start == week_start,
                RatingEvent.created_at < before,
            )
        )
        return int(total or 0)

    async def sum_points_between(
        self,
        session: AsyncSession,
        user_id: UUID,
        start: datetime,
        end: datetime,
    ) -> int:
        total = await session.scalar(
            select(func.coalesce(func.sum(RatingEvent.points), 0)).where(
                RatingEvent.user_id == user_id,
                RatingEvent.created_at >= start,
                RatingEvent.created_at < end,
            )
        )
        return int(total or 0)

    async def count_test_set_events(
        self,
        session: AsyncSession,
        user_id: UUID,
        test_set_id: UUID,
    ) -> int:
        count = await session.scalar(
            select(func.count())
            .select_from(RatingEvent)
            .where(
                RatingEvent.user_id == user_id,
                RatingEvent.test_set_id == test_set_id,
                RatingEvent.source == "test",
            )
        )
        return int(count or 0)

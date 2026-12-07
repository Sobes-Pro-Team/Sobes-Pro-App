from dataclasses import dataclass
from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.connection import Database
from app.core.db.rating_models import (
    LeagueGroup,
    LeagueMember,
    UserLeagueState,
    UserRating,
)
from app.modules.tests import scoring
from app.modules.rating.repository import LeagueRepository
from app.modules.rating.schemas import (
    LeagueEntryOut,
    LeagueGroupOut,
    LeagueMeOut,
    LeagueOverviewOut,
    LeagueWeekOut,
    WeekIntroOut,
)
from app.modules.rating.weeks import (
    current_week_start,
    day_bounds,
    previous_week_start,
    week_bounds,
    week_end,
    week_start_for,
)
from app.modules.tests.rating_schemas import LeagueOut


@dataclass(frozen=True)
class LeagueSummary:
    league: scoring.League
    weekly_points: int
    rank: int | None
    rank_delta: int | None
    week_start: date
    week_end: datetime
    opt_out: bool
    intro: WeekIntroOut | None


def _league_out(league: scoring.League) -> LeagueOut:
    return LeagueOut(code=league.code, title=league.title, short=league.short)


class LeagueService:
    def __init__(self, database: Database) -> None:
        self.db = database
        self.repo = LeagueRepository()

    async def overview(self, user_id: UUID) -> LeagueOverviewOut:
        async with self.db.session() as session:
            return await self._overview(session, user_id)

    async def summary(
        self,
        session: AsyncSession,
        user_id: UUID,
        now: datetime | None = None,
    ) -> LeagueSummary:
        return await self._summary(session, user_id, now or datetime.now(timezone.utc))

    async def add_points(
        self,
        session: AsyncSession,
        user_id: UUID,
        points: int,
        when: datetime | None = None,
    ) -> LeagueSummary:
        moment = when or datetime.now(timezone.utc)
        state = await self._state(session, user_id)
        await self._finalize_before(session, week_start_for(moment), moment)
        if state.opt_out:
            return await self._summary(session, user_id, moment)
        week_start = week_start_for(moment)
        member, _, created = await self._ensure_member(
            session, user_id, state.league, week_start
        )
        if not created:
            member.points += points
        await session.flush()
        return await self._summary(session, user_id, moment)

    async def mark_intro_seen(self, user_id: UUID) -> None:
        async with self.db.session() as session:
            state = await self._state(session, user_id)
            state.intro_seen_at = datetime.now(timezone.utc)

    async def set_opt_out(self, user_id: UUID, opt_out: bool) -> None:
        async with self.db.session() as session:
            state = await self._state(session, user_id)
            state.opt_out = opt_out
            now = datetime.now(timezone.utc)
            week_start = week_start_for(now)
            if opt_out:
                member = await self.repo.get_member(
                    session, user_id, week_start
                )
                if member is not None:
                    await session.delete(member)
            else:
                await self._finalize_before(session, week_start, now)
                await self._ensure_member(
                    session, user_id, state.league, week_start
                )

    async def _overview(
        self, session: AsyncSession, user_id: UUID
    ) -> LeagueOverviewOut:
        now = datetime.now(timezone.utc)
        summary = await self._summary(session, user_id, now)
        week_start = summary.week_start
        if summary.opt_out:
            return LeagueOverviewOut(
                week=LeagueWeekOut(
                    start=week_start, end=week_end(week_start)
                ),
                league=_league_out(summary.league),
                group=LeagueGroupOut(
                    size=0,
                    promotion_zone=scoring.PROMOTION_ZONE,
                    demotion_zone=scoring.DEMOTION_ZONE,
                    promotion_threshold=scoring.PROMOTION_MIN_POINTS,
                ),
                me=None,
                entries=[],
                intro=summary.intro,
                opt_out=True,
            )

        state = await self._state(session, user_id)
        member, group, _ = await self._ensure_member(
            session, user_id, state.league, week_start
        )
        rows = await self.repo.list_members_with_users(session, group.id)
        entries: list[LeagueEntryOut] = []
        me: LeagueEntryOut | None = None
        for index, (row_member, user) in enumerate(rows, start=1):
            name = (user.display_name or "Пользователь").strip() or "Пользователь"
            entry = LeagueEntryOut(
                rank=index,
                user_id=user.id,
                display_name=name,
                initial=name[:1].upper(),
                avatar_url=user.avatar_url,
                points=row_member.points,
                is_me=user.id == user_id,
            )
            entries.append(entry)
            if entry.is_me:
                me = entry

        rank = me.rank if me else 1
        points = me.points if me else 0
        promotion_zone = min(scoring.PROMOTION_ZONE, len(entries))
        demotion_zone = min(
            scoring.DEMOTION_ZONE, max(0, len(entries) - 5)
        )
        fifth = (
            entries[promotion_zone - 1].points if promotion_zone else 0
        )
        gap = max(0, fifth - points) if rank > promotion_zone else 0
        me_out = LeagueMeOut(
            rank=rank,
            points=points,
            gap_to_promotion=gap,
            in_promotion=rank <= promotion_zone,
            in_demotion=rank > len(entries) - demotion_zone,
        )
        return LeagueOverviewOut(
            week=LeagueWeekOut(start=week_start, end=week_end(week_start)),
            league=_league_out(summary.league),
            group=LeagueGroupOut(
                size=len(entries),
                promotion_zone=promotion_zone,
                demotion_zone=demotion_zone,
                promotion_threshold=scoring.PROMOTION_MIN_POINTS,
            ),
            me=me_out,
            entries=entries,
            intro=summary.intro,
            opt_out=False,
        )

    async def _summary(
        self,
        session: AsyncSession,
        user_id: UUID,
        now: datetime,
    ) -> LeagueSummary:
        state = await self._state(session, user_id)
        await self._finalize_before(session, week_start_for(now), now)
        week_start = week_start_for(now)
        if state.opt_out:
            weekly = await self.repo.sum_week_points(
                session, user_id, week_start
            )
            return LeagueSummary(
                league=scoring.league_by_code(state.league),
                weekly_points=weekly,
                rank=None,
                rank_delta=None,
                week_start=week_start,
                week_end=week_end(week_start),
                opt_out=True,
                intro=None,
            )

        member, group, _ = await self._ensure_member(
            session, user_id, state.league, week_start
        )
        rank = await self.repo.rank_in_group(
            session, group.id, user_id, member.points
        )
        delta = await self._rank_delta(
            session, user_id, group, member, rank, now
        )
        return LeagueSummary(
            league=scoring.league_by_code(state.league),
            weekly_points=member.points,
            rank=rank,
            rank_delta=delta,
            week_start=week_start,
            week_end=week_end(week_start),
            opt_out=False,
            intro=await self._intro(session, state, now),
        )

    async def _state(
        self, session: AsyncSession, user_id: UUID
    ) -> UserLeagueState:
        state = await self.repo.get_state(session, user_id)
        if state is None:
            state = self.repo.add_state(session, user_id)
            await session.flush()
        return state

    async def _ensure_member(
        self,
        session: AsyncSession,
        user_id: UUID,
        league: str,
        week_start: date,
    ) -> tuple[LeagueMember, LeagueGroup, bool]:
        member = await self.repo.get_member(session, user_id, week_start)
        if member is not None:
            group = await self.repo.get_group(session, member.group_id)
            if group is None:
                raise RuntimeError("League member points to a missing group")
            return member, group, False

        group = await self.repo.find_or_create_group(
            session, week_start, league
        )
        points = await self.repo.sum_week_points(session, user_id, week_start)
        member = self.repo.add_member(
            session,
            group_id=group.id,
            user_id=user_id,
            week_start=week_start,
            points=points,
        )
        await session.flush()
        return member, group, True

    async def _finalize_before(
        self,
        session: AsyncSession,
        before_week: date,
        now: datetime,
    ) -> None:
        groups = await self.repo.list_unfinalized_groups(session, before_week)
        for group in groups:
            await self._finalize_group(session, group, now)

    async def _finalize_group(
        self,
        session: AsyncSession,
        group: LeagueGroup,
        now: datetime,
    ) -> None:
        rows = await self.repo.list_members_with_totals(session, group.id)
        active: list[tuple[LeagueMember, int, UserLeagueState]] = []
        for member, total in rows:
            state = await self._state(session, member.user_id)
            if state.opt_out:
                member.outcome = "opted_out"
                member.final_rank = None
                continue
            active.append((member, total, state))
        count = len(active)
        promote_count = min(scoring.PROMOTION_ZONE, count)
        demote_count = min(scoring.DEMOTION_ZONE, max(0, count - 5))
        base = scoring.league_by_code(group.league)
        for index, (member, _total, state) in enumerate(active, start=1):
            outcome = "stayed"
            new_league = base
            if (
                index <= promote_count
                and member.points >= scoring.PROMOTION_MIN_POINTS
                and scoring.next_league(base.code) is not None
            ):
                outcome = "promoted"
                new_league = scoring.next_league(base.code) or base
            elif (
                index > count - demote_count
                and scoring.previous_league(base.code) is not None
            ):
                outcome = "demoted"
                new_league = scoring.previous_league(base.code) or base

            state.league = new_league.code
            state.last_outcome = outcome
            state.last_outcome_week = group.week_start
            state.last_week_points = member.points
            state.last_week_rank = index
            if outcome != "stayed":
                state.intro_seen_at = None
            member.final_rank = index
            member.outcome = outcome
        group.finalized_at = now
        await session.flush()

    async def _rank_delta(
        self,
        session: AsyncSession,
        user_id: UUID,
        group: LeagueGroup,
        member: LeagueMember,
        current_rank: int,
        now: datetime,
    ) -> int | None:
        day_start, _ = day_bounds(now)
        if not await self.repo.has_week_events_before(
            session, user_id, group.week_start, day_start
        ):
            return None
        prior_points = await self.repo.sum_points_before(
            session, user_id, group.week_start, day_start
        )
        prior_rank = await self.repo.rank_in_group_before(
            session,
            group.id,
            group.week_start,
            user_id,
            prior_points,
            day_start,
        )
        return prior_rank - current_rank

    async def _intro(
        self,
        session: AsyncSession,
        state: UserLeagueState,
        now: datetime,
    ) -> WeekIntroOut | None:
        if state.last_outcome not in ("promoted", "demoted"):
            return None
        if state.last_outcome_week != previous_week_start(
            current_week_start(now)
        ):
            return None
        if state.intro_seen_at is not None:
            return None
        rating = await session.get(UserRating, state.user_id)
        from_league = None
        if state.last_outcome == "promoted":
            from_league = scoring.previous_league(state.league)
        elif state.last_outcome == "demoted":
            from_league = scoring.next_league(state.league)
        return WeekIntroOut(
            type=state.last_outcome,
            league=_league_out(scoring.league_by_code(state.league)),
            from_league=_league_out(from_league) if from_league else None,
            points=state.last_week_points,
            rank=state.last_week_rank or 1,
            streak_days=rating.current_streak if rating else 0,
        )

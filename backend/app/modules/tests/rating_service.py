from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.connection import Database
from app.core.db.models import TestAttempt, TestSet
from app.core.db.rating_models import RatingEvent, UserRating
from app.modules.rating.service import LeagueService, LeagueSummary
from app.modules.rating.weeks import day_bounds, week_start_for
from app.modules.tests import scoring
from app.modules.tests.rating_repository import RatingRepository
from app.modules.tests.rating_schemas import LeagueOut, RatingProfileOut


@dataclass(frozen=True)
class AttemptAward:
    points: int
    correct_points: int
    completion_bonus: int
    daily_bonus: int
    difficulty_bp: int
    repeat_bp: int
    daily_cap_bp: int
    multiplier_bp: int
    streak_days: int
    total_points: int
    weekly_points: int
    league: LeagueOut
    league_rank: int
    rank_delta: int | None


def _league_out(league: scoring.League) -> LeagueOut:
    return LeagueOut(code=league.code, title=league.title, short=league.short)


def _next_streak(rating: UserRating, today: date) -> int:
    last = rating.last_played_on
    if last == today:
        return max(rating.current_streak, 1)
    if last == today - timedelta(days=1):
        return rating.current_streak + 1
    return 1


def _display_streak(rating: UserRating | None, today: date) -> int:
    if rating is None or rating.last_played_on is None:
        return 0
    if rating.last_played_on in (today, today - timedelta(days=1)):
        return rating.current_streak
    return 0


class RatingService:
    def __init__(self, database: Database) -> None:
        self.db = database
        self.repo = RatingRepository()
        self.leagues = LeagueService(database)

    async def profile(self, user_id: UUID) -> RatingProfileOut:
        async with self.db.session() as session:
            return await self._profile(session, user_id)

    async def award_attempt(
        self,
        session: AsyncSession,
        attempt: TestAttempt,
    ) -> AttemptAward:
        existing = await self.repo.get_event(session, attempt.id)
        if existing is not None:
            return await self._award_from_event(session, attempt, existing)

        now = datetime.now(timezone.utc)
        day_start, day_end = day_bounds(now)
        if attempt.answered_count <= 0:
            return await self._empty_award(session, attempt, now)

        today = now.date()
        tests_today = await self.repo.count_test_events_between(
            session,
            attempt.user_id,
            day_start,
            day_end,
        )
        rating = await self.repo.get_rating(
            session, attempt.user_id, for_update=True
        )
        if rating is None:
            rating = self.repo.add_rating(session, attempt.user_id)
            await session.flush()

        test_set = await session.get(TestSet, attempt.test_set_id)
        difficulty = test_set.difficulty if test_set else "easy"
        repeat_index = await self.leagues.repo.count_test_set_events(
            session, attempt.user_id, attempt.test_set_id
        )
        daily_before = await self.leagues.repo.sum_points_between(
            session, attempt.user_id, day_start, day_end
        )
        streak = _next_streak(rating, today)
        breakdown = scoring.calculate(
            correct_count=attempt.correct_count,
            total_count=attempt.total_count,
            answered_count=attempt.answered_count,
            first_test_of_day=tests_today == 0,
            streak_days=streak,
            difficulty=difficulty,
            repeat_index=repeat_index,
            daily_points_before=daily_before,
        )
        week_start = week_start_for(now)
        event = RatingEvent(
            user_id=attempt.user_id,
            attempt_id=attempt.id,
            test_set_id=attempt.test_set_id,
            language_id=attempt.language_id,
            source="test",
            week_start=week_start,
            points=breakdown.points,
            correct_points=breakdown.correct_points,
            completion_bonus=breakdown.completion_bonus,
            daily_bonus=breakdown.daily_bonus,
            difficulty_bp=breakdown.difficulty_bp,
            repeat_multiplier_bp=breakdown.repeat_bp,
            daily_cap_bp=breakdown.daily_cap_bp,
            streak_multiplier_bp=breakdown.streak_bp,
            streak_days=streak,
            correct_count=attempt.correct_count,
            total_count=attempt.total_count,
        )
        try:
            async with session.begin_nested():
                self.repo.add_event(session, event)
                await session.flush()
        except IntegrityError:
            existing = await self.repo.get_event(session, attempt.id)
            if existing is None:
                raise
            return await self._award_from_event(session, attempt, existing)

        self._apply_rating(rating, attempt, breakdown, streak, today)
        bonus_points = await self._award_milestones(
            session, rating, attempt.user_id, streak, now, week_start
        )
        await session.flush()
        summary = await self.leagues.add_points(
            session,
            attempt.user_id,
            breakdown.points + bonus_points,
            now,
        )
        return await self._award_from_values(
            session,
            attempt.user_id,
            points=breakdown.points,
            correct_points=breakdown.correct_points,
            completion_bonus=breakdown.completion_bonus,
            daily_bonus=breakdown.daily_bonus,
            difficulty_bp=breakdown.difficulty_bp,
            repeat_bp=breakdown.repeat_bp,
            daily_cap_bp=breakdown.daily_cap_bp,
            multiplier_bp=breakdown.streak_bp,
            streak_days=streak,
            total_points=rating.total_points,
            summary=summary,
        )

    async def _profile(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> RatingProfileOut:
        now = datetime.now(timezone.utc)
        day_start, day_end = day_bounds(now)
        rating = await self.repo.get_rating(session, user_id)
        tests_today = await self.repo.count_test_events_between(
            session,
            user_id,
            day_start,
            day_end,
        )
        summary = await self.leagues.summary(session, user_id, now)
        streak = _display_streak(rating, now.date())
        return RatingProfileOut(
            total_points=rating.total_points if rating else 0,
            weekly_points=summary.weekly_points,
            tests_completed=rating.tests_completed if rating else 0,
            correct_answers=rating.correct_answers if rating else 0,
            best_accuracy=rating.best_accuracy if rating else 0,
            streak_days=streak,
            streak_multiplier=scoring.streak_multiplier_bp(streak) / 100,
            league=_league_out(summary.league),
            league_rank=summary.rank or 0,
            rank_delta=summary.rank_delta,
            tests_today=tests_today,
            daily_goal=scoring.DAILY_GOAL,
            week_end=summary.week_end,
            opt_out=summary.opt_out,
        )

    async def _empty_award(
        self,
        session: AsyncSession,
        attempt: TestAttempt,
        now: datetime,
    ) -> AttemptAward:
        rating = await self.repo.get_rating(session, attempt.user_id)
        summary = await self.leagues.summary(session, attempt.user_id, now)
        return await self._award_from_values(
            session,
            attempt.user_id,
            points=0,
            correct_points=0,
            completion_bonus=0,
            daily_bonus=0,
            difficulty_bp=100,
            repeat_bp=100,
            daily_cap_bp=100,
            multiplier_bp=100,
            streak_days=rating.current_streak if rating else 0,
            total_points=rating.total_points if rating else 0,
            summary=summary,
        )

    async def _award_from_event(
        self,
        session: AsyncSession,
        attempt: TestAttempt,
        event: RatingEvent,
    ) -> AttemptAward:
        rating = await self.repo.get_rating(session, attempt.user_id)
        summary = await self.leagues.summary(
            session, attempt.user_id, datetime.now(timezone.utc)
        )
        return await self._award_from_values(
            session,
            attempt.user_id,
            points=event.points,
            correct_points=event.correct_points,
            completion_bonus=event.completion_bonus,
            daily_bonus=event.daily_bonus,
            difficulty_bp=event.difficulty_bp,
            repeat_bp=event.repeat_multiplier_bp,
            daily_cap_bp=event.daily_cap_bp,
            multiplier_bp=event.streak_multiplier_bp,
            streak_days=event.streak_days,
            total_points=rating.total_points if rating else event.points,
            summary=summary,
        )

    async def _award_from_values(
        self,
        session: AsyncSession,
        user_id: UUID,
        *,
        points: int,
        correct_points: int,
        completion_bonus: int,
        daily_bonus: int,
        difficulty_bp: int,
        repeat_bp: int,
        daily_cap_bp: int,
        multiplier_bp: int,
        streak_days: int,
        total_points: int,
        summary: LeagueSummary,
    ) -> AttemptAward:
        return AttemptAward(
            points=points,
            correct_points=correct_points,
            completion_bonus=completion_bonus,
            daily_bonus=daily_bonus,
            difficulty_bp=difficulty_bp,
            repeat_bp=repeat_bp,
            daily_cap_bp=daily_cap_bp,
            multiplier_bp=multiplier_bp,
            streak_days=streak_days,
            total_points=total_points,
            weekly_points=summary.weekly_points,
            league=_league_out(summary.league),
            league_rank=summary.rank or 0,
            rank_delta=summary.rank_delta,
        )

    async def _award_milestones(
        self,
        session: AsyncSession,
        rating: UserRating,
        user_id: UUID,
        streak: int,
        now: datetime,
        week_start: date,
    ) -> int:
        bonus = 0
        for days, points in ((7, 30), (30, 100)):
            if streak != days:
                continue
            key = f"streak-{days}:{user_id}"
            if await self.repo.get_event_by_dedupe(session, key):
                continue
            event = RatingEvent(
                user_id=user_id,
                source="streak",
                dedupe_key=key,
                week_start=week_start,
                points=points,
                correct_points=0,
                completion_bonus=0,
                daily_bonus=0,
                difficulty_bp=100,
                repeat_multiplier_bp=100,
                daily_cap_bp=100,
                streak_multiplier_bp=100,
                streak_days=streak,
                correct_count=0,
                total_count=0,
            )
            try:
                async with session.begin_nested():
                    self.repo.add_event(session, event)
                    await session.flush()
            except IntegrityError:
                continue
            rating.total_points += points
            bonus += points
        return bonus

    def _apply_rating(
        self,
        rating: UserRating,
        attempt: TestAttempt,
        breakdown: scoring.ScoreBreakdown,
        streak: int,
        today: date,
    ) -> None:
        rating.total_points += breakdown.points
        rating.tests_completed += 1
        rating.correct_answers += attempt.correct_count
        if attempt.total_count:
            accuracy = round(attempt.correct_count * 100 / attempt.total_count)
            rating.best_accuracy = max(rating.best_accuracy, accuracy)
        rating.current_streak = streak
        rating.longest_streak = max(rating.longest_streak, streak)
        rating.last_played_on = today

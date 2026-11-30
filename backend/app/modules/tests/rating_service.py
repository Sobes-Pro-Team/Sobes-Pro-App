from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.connection import Database
from app.core.db.models import TestAttempt
from app.core.db.rating_models import RatingEvent, UserRating
from app.modules.tests import scoring
from app.modules.tests.rating_repository import RatingRepository
from app.modules.tests.rating_schemas import LeagueOut, RatingProfileOut


@dataclass(frozen=True)
class AttemptAward:
    points: int
    correct_points: int
    completion_bonus: int
    daily_bonus: int
    multiplier_bp: int
    streak_days: int
    total_points: int
    league: LeagueOut
    league_rank: int
    rank_delta: int | None


def _utc_day_start(moment: datetime) -> datetime:
    return moment.astimezone(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )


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
        day_start = _utc_day_start(now)
        if attempt.answered_count <= 0:
            return await self._empty_award(session, attempt, day_start)

        today = now.date()
        tests_today = await self.repo.count_events_between(
            session,
            attempt.user_id,
            day_start,
            day_start + timedelta(days=1),
        )
        rating = await self.repo.get_rating(
            session, attempt.user_id, for_update=True
        )
        if rating is None:
            rating = self.repo.add_rating(session, attempt.user_id)
            await session.flush()

        streak = _next_streak(rating, today)
        breakdown = scoring.calculate(
            correct_count=attempt.correct_count,
            total_count=attempt.total_count,
            answered_count=attempt.answered_count,
            first_test_of_day=tests_today == 0,
            streak_days=streak,
        )
        event = RatingEvent(
            user_id=attempt.user_id,
            attempt_id=attempt.id,
            language_id=attempt.language_id,
            points=breakdown.points,
            correct_points=breakdown.correct_points,
            completion_bonus=breakdown.completion_bonus,
            daily_bonus=breakdown.daily_bonus,
            streak_multiplier_bp=breakdown.multiplier_bp,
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
        await session.flush()
        return await self._award_from_values(
            session,
            attempt.user_id,
            points=breakdown.points,
            correct_points=breakdown.correct_points,
            completion_bonus=breakdown.completion_bonus,
            daily_bonus=breakdown.daily_bonus,
            multiplier_bp=breakdown.multiplier_bp,
            streak_days=streak,
            total_points=rating.total_points,
            day_start=day_start,
        )

    async def _profile(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> RatingProfileOut:
        now = datetime.now(timezone.utc)
        day_start = _utc_day_start(now)
        rating = await self.repo.get_rating(session, user_id)
        tests_today = await self.repo.count_events_between(
            session,
            user_id,
            day_start,
            day_start + timedelta(days=1),
        )
        total = rating.total_points if rating else 0
        streak = _display_streak(rating, now.date())
        rank = await self.repo.rank_in_league(session, user_id, total)
        delta = await self._rank_delta(session, user_id, rank, day_start)
        return RatingProfileOut(
            total_points=total,
            tests_completed=rating.tests_completed if rating else 0,
            correct_answers=rating.correct_answers if rating else 0,
            best_accuracy=rating.best_accuracy if rating else 0,
            streak_days=streak,
            streak_multiplier=scoring.streak_multiplier_bp(streak) / 100,
            league=_league_out(scoring.league_for_points(total)),
            league_rank=rank,
            rank_delta=delta,
            tests_today=tests_today,
            daily_goal=scoring.DAILY_GOAL,
        )

    async def _empty_award(
        self,
        session: AsyncSession,
        attempt: TestAttempt,
        day_start: datetime,
    ) -> AttemptAward:
        rating = await self.repo.get_rating(session, attempt.user_id)
        return await self._award_from_values(
            session,
            attempt.user_id,
            points=0,
            correct_points=0,
            completion_bonus=0,
            daily_bonus=0,
            multiplier_bp=100,
            streak_days=rating.current_streak if rating else 0,
            total_points=rating.total_points if rating else 0,
            day_start=day_start,
        )

    async def _award_from_event(
        self,
        session: AsyncSession,
        attempt: TestAttempt,
        event: RatingEvent,
    ) -> AttemptAward:
        rating = await self.repo.get_rating(session, attempt.user_id)
        return await self._award_from_values(
            session,
            attempt.user_id,
            points=event.points,
            correct_points=event.correct_points,
            completion_bonus=event.completion_bonus,
            daily_bonus=event.daily_bonus,
            multiplier_bp=event.streak_multiplier_bp,
            streak_days=event.streak_days,
            total_points=rating.total_points if rating else event.points,
            day_start=_utc_day_start(datetime.now(timezone.utc)),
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
        multiplier_bp: int,
        streak_days: int,
        total_points: int,
        day_start: datetime,
    ) -> AttemptAward:
        rank = await self.repo.rank_in_league(session, user_id, total_points)
        delta = await self._rank_delta(session, user_id, rank, day_start)
        return AttemptAward(
            points=points,
            correct_points=correct_points,
            completion_bonus=completion_bonus,
            daily_bonus=daily_bonus,
            multiplier_bp=multiplier_bp,
            streak_days=streak_days,
            total_points=total_points,
            league=_league_out(scoring.league_for_points(total_points)),
            league_rank=rank,
            rank_delta=delta,
        )

    async def _rank_delta(
        self,
        session: AsyncSession,
        user_id: UUID,
        current_rank: int,
        day_start: datetime,
    ) -> int | None:
        if not await self.repo.has_events_before(session, user_id, day_start):
            return None
        prior_points = await self.repo.sum_points_before(
            session, user_id, day_start
        )
        prior_rank = await self.repo.rank_in_league_before(
            session, prior_points, day_start
        )
        return prior_rank - current_rank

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

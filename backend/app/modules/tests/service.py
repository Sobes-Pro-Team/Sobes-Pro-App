from collections import Counter
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select

from app.core.db.connection import Database
from app.core.db.models import (
    TestAttempt,
    TestAttemptAnswer,
    TestLanguage,
    TestQuestion,
    TestSet,
)
from app.modules.tests import scoring
from app.modules.tests.rating_service import AttemptAward, RatingService
from app.modules.tests.schemas import (
    TestAnswerCreate,
    TestAnswerOut,
    TestAttemptOut,
    TestAttemptSummary,
    TestLanguageOut,
    TestPointsBreakdown,
    TestQuestionOut,
    TestResultOut,
    TestStatsOut,
    TestWrongQuestion,
)


class TestNotFoundError(Exception):
    pass


class TestValidationError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class TestService:
    def __init__(self, database: Database, ratings: RatingService) -> None:
        self.db = database
        self.ratings = ratings

    async def list_languages(self, user_id: UUID) -> list[TestLanguageOut]:
        async with self.db.session() as session:
            languages = (
                await session.scalars(
                    select(TestLanguage).order_by(TestLanguage.position)
                )
            ).all()
            attempts = (
                await session.scalars(
                    select(TestAttempt).where(
                        TestAttempt.user_id == user_id,
                        TestAttempt.status == "finished",
                    )
                )
            ).all()
            best, counts = self._language_results(attempts)
            result: list[TestLanguageOut] = []
            for language in languages:
                count = await session.scalar(
                    select(func.count())
                    .select_from(TestSet)
                    .where(TestSet.language_id == language.id)
                )
                best_correct, best_total = best.get(language.id, (0, 0))
                result.append(
                    TestLanguageOut(
                        slug=language.slug,
                        title=language.title,
                        icon=language.icon,
                        tests_count=int(count or 0),
                        best_correct=best_correct,
                        best_total=best_total,
                        attempts_count=counts.get(language.id, 0),
                    )
                )
            return result

    async def get_stats(self, user_id: UUID) -> TestStatsOut:
        async with self.db.session() as session:
            count = await session.scalar(
                select(func.count())
                .select_from(TestAttempt)
                .where(
                    TestAttempt.user_id == user_id,
                    TestAttempt.status == "finished",
                )
            )
            return TestStatsOut(completed_count=int(count or 0))

    async def start_attempt(
        self,
        user_id: UUID,
        language_slug: str,
    ) -> TestAttemptOut:
        async with self.db.session() as session:
            language = await session.scalar(
                select(TestLanguage).where(TestLanguage.slug == language_slug)
            )
            if language is None:
                raise TestNotFoundError(f"Язык тестов не найден: {language_slug}")

            test_sets = (
                await session.scalars(
                    select(TestSet)
                    .where(TestSet.language_id == language.id)
                    .order_by(TestSet.position)
                )
            ).all()
            if not test_sets:
                raise TestNotFoundError("Для языка нет тестов.")

            # One shared "test of the day" per language for fair ratings.
            today = datetime.now(timezone.utc).date().toordinal()
            test_set = test_sets[today % len(test_sets)]
            questions = (
                await session.scalars(
                    select(TestQuestion)
                    .where(TestQuestion.test_set_id == test_set.id)
                    .order_by(TestQuestion.position)
                )
            ).all()
            if not questions:
                raise TestNotFoundError("В тесте нет вопросов.")

            attempt = TestAttempt(
                user_id=user_id,
                language_id=language.id,
                test_set_id=test_set.id,
                status="in_progress",
                correct_count=0,
                answered_count=0,
                total_count=len(questions),
            )
            session.add(attempt)
            await session.flush()

            return TestAttemptOut(
                attempt_id=attempt.id,
                language=language.slug,
                language_title=language.title,
                total=len(questions),
                questions=[
                    TestQuestionOut(
                        id=question.id,
                        question=question.text,
                        options=list(question.options or []),
                    )
                    for question in questions
                ],
            )

    async def answer(
        self,
        user_id: UUID,
        attempt_id: UUID,
        payload: TestAnswerCreate,
    ) -> TestAnswerOut:
        async with self.db.session() as session:
            attempt = await session.get(TestAttempt, attempt_id)
            if attempt is None or attempt.user_id != user_id:
                raise TestNotFoundError("Попытка теста не найдена.")
            if attempt.status != "in_progress":
                raise TestValidationError(
                    "attempt_finished",
                    "Эта попытка уже завершена.",
                    status_code=409,
                )

            question = await session.get(TestQuestion, payload.question_id)
            if question is None or question.test_set_id != attempt.test_set_id:
                raise TestNotFoundError("Вопрос не найден в этой попытке.")

            existing = await session.scalar(
                select(TestAttemptAnswer).where(
                    TestAttemptAnswer.attempt_id == attempt.id,
                    TestAttemptAnswer.question_id == question.id,
                )
            )
            if existing is not None:
                raise TestValidationError(
                    "already_answered",
                    "На этот вопрос уже дан ответ.",
                    status_code=409,
                )

            options = list(question.options or [])
            if payload.selected_index < 0 or payload.selected_index >= len(options):
                raise TestValidationError(
                    "invalid_option",
                    "Выбран недопустимый вариант ответа.",
                )

            is_correct = payload.selected_index == question.correct_index
            attempt.answered_count += 1
            if is_correct:
                attempt.correct_count += 1

            finished = (
                attempt.total_count > 0
                and attempt.answered_count >= attempt.total_count
            )
            if finished:
                attempt.status = "finished"
                attempt.finished_at = datetime.now(timezone.utc)

            session.add(
                TestAttemptAnswer(
                    attempt_id=attempt.id,
                    question_id=question.id,
                    selected_index=payload.selected_index,
                    is_correct=is_correct,
                )
            )
            await session.flush()

            if finished:
                await self.ratings.award_attempt(session, attempt)

            return TestAnswerOut(
                question_id=question.id,
                selected_index=payload.selected_index,
                correct_index=question.correct_index,
                correct_option=options[question.correct_index],
                is_correct=is_correct,
                points=(
                    scoring.BASE_POINTS_PER_CORRECT if is_correct else 0
                ),
                attempt_points=(
                    attempt.correct_count * scoring.BASE_POINTS_PER_CORRECT
                ),
                correct_streak=await self._correct_streak(session, attempt.id),
                answered_count=attempt.answered_count,
                correct_count=attempt.correct_count,
                finished=finished,
            )

    async def finish(self, user_id: UUID, attempt_id: UUID) -> TestResultOut:
        async with self.db.session() as session:
            attempt = await session.get(TestAttempt, attempt_id)
            if attempt is None or attempt.user_id != user_id:
                raise TestNotFoundError("Попытка теста не найдена.")

            if attempt.status == "in_progress":
                attempt.status = "finished"
                attempt.finished_at = datetime.now(timezone.utc)
                await session.flush()

            award = await self.ratings.award_attempt(session, attempt)
            return await self._result(session, attempt, award)

    async def list_attempts(self, user_id: UUID) -> list[TestAttemptSummary]:
        async with self.db.session() as session:
            attempts = (
                await session.scalars(
                    select(TestAttempt)
                    .where(TestAttempt.user_id == user_id)
                    .order_by(TestAttempt.created_at.desc())
                )
            ).all()
            result: list[TestAttemptSummary] = []
            for attempt in attempts:
                language = await session.get(TestLanguage, attempt.language_id)
                result.append(
                    TestAttemptSummary(
                        id=attempt.id,
                        language=language.slug if language else "",
                        language_title=language.title if language else "",
                        correct_count=attempt.correct_count,
                        total=attempt.total_count,
                        lives=attempt.lives,
                        status=attempt.status,
                        created_at=attempt.created_at,
                        finished_at=attempt.finished_at,
                    )
                )
            return result

    async def _result(
        self,
        session,
        attempt: TestAttempt,
        award: AttemptAward,
    ) -> TestResultOut:
        language = await session.get(TestLanguage, attempt.language_id)
        questions = {
            question.id: question
            for question in (
                await session.scalars(
                    select(TestQuestion).where(
                        TestQuestion.test_set_id == attempt.test_set_id
                    )
                )
            ).all()
        }
        answers = (
            await session.scalars(
                select(TestAttemptAnswer).where(
                    TestAttemptAnswer.attempt_id == attempt.id
                )
            )
        ).all()

        wrong: list[TestWrongQuestion] = []
        for answer in answers:
            question = questions.get(answer.question_id)
            if question is None or answer.is_correct:
                continue
            options = list(question.options or [])
            wrong.append(
                TestWrongQuestion(
                    question=question.text,
                    options=options,
                    selected_index=answer.selected_index,
                    correct_index=question.correct_index,
                    correct_option=options[question.correct_index],
                )
            )

        return TestResultOut(
            attempt_id=attempt.id,
            language=language.slug if language else "",
            language_title=language.title if language else "",
            correct_count=attempt.correct_count,
            total=attempt.total_count,
            points_earned=award.points,
            points_breakdown=TestPointsBreakdown(
                correct=award.correct_points,
                completion=award.completion_bonus,
                first_of_day=award.daily_bonus,
                difficulty=award.difficulty_bp / 100,
                repeat=award.repeat_bp / 100,
                daily_cap=award.daily_cap_bp / 100,
                multiplier=award.multiplier_bp / 100,
            ),
            total_points=award.total_points,
            weekly_points=award.weekly_points,
            streak_days=award.streak_days,
            league=award.league,
            league_rank=award.league_rank,
            rank_delta=award.rank_delta,
            wrong_questions=wrong,
        )

    @staticmethod
    def _language_results(
        attempts: list[TestAttempt],
    ) -> tuple[dict[UUID, tuple[int, int]], dict[UUID, int]]:
        best: dict[UUID, tuple[int, int]] = {}
        counts: Counter[UUID] = Counter()
        for attempt in attempts:
            counts[attempt.language_id] += 1
            previous = best.get(attempt.language_id)
            if previous is None or attempt.correct_count > previous[0]:
                best[attempt.language_id] = (
                    attempt.correct_count,
                    attempt.total_count,
                )
        return best, counts

    @staticmethod
    async def _correct_streak(session, attempt_id: UUID) -> int:
        answers = (
            await session.scalars(
                select(TestAttemptAnswer)
                .join(
                    TestQuestion,
                    TestQuestion.id == TestAttemptAnswer.question_id,
                )
                .where(TestAttemptAnswer.attempt_id == attempt_id)
                .order_by(TestQuestion.position)
            )
        ).all()
        streak = 0
        for answer in reversed(answers):
            if not answer.is_correct:
                break
            streak += 1
        return streak

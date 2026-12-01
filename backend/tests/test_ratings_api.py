from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select

from app.core.db.models import (
    TestAttempt as AttemptModel,
    TestLanguage as LanguageModel,
    TestQuestion as QuestionModel,
    TestSet as SetModel,
    User,
)
from app.core.db.rating_models import (
    LeagueGroup,
    LeagueMember,
    RatingEvent,
    UserRating,
)
from app.modules.rating.weeks import week_start_for

TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000001")
RIVAL_USER_ID = UUID("00000000-0000-0000-0000-000000000002")


async def _correct_index(db, question_id: str) -> tuple[int, int]:
    async with db.session() as session:
        question = await session.get(QuestionModel, UUID(question_id))
        assert question is not None
        return question.correct_index, len(question.options or [])


async def _answer_all(client, db, attempt: dict, pattern: list[bool]) -> list[dict]:
    responses: list[dict] = []
    for question, should_be_correct in zip(attempt["questions"], pattern):
        index, options_count = await _correct_index(db, question["id"])
        if not should_be_correct:
            index = (index + 1) % options_count
        response = await client.post(
            f"/api/v1/tests/attempts/{attempt['attempt_id']}/answers",
            json={"question_id": question["id"], "selected_index": index},
        )
        assert response.status_code == 200
        responses.append(response.json())
    return responses


async def _start(client, language: str = "python") -> dict:
    response = await client.post(
        "/api/v1/tests/attempts",
        json={"language": language},
    )
    assert response.status_code == 200
    return response.json()


async def test_finish_awards_points_and_is_idempotent(client, db) -> None:
    attempt = await _start(client)
    answers = await _answer_all(client, db, attempt, [True] * 10)

    assert answers[-1]["finished"] is True
    assert answers[-1]["attempt_points"] == 20
    assert answers[-1]["correct_streak"] == 10

    finish = await client.post(
        f"/api/v1/tests/attempts/{attempt['attempt_id']}/finish"
    )
    assert finish.status_code == 200
    result = finish.json()
    assert result["points_earned"] == 35
    assert result["points_breakdown"] == {
        "correct": 20,
        "completion": 10,
        "first_of_day": 5,
        "difficulty": 1.0,
        "repeat": 1.0,
        "daily_cap": 1.0,
        "multiplier": 1.0,
    }
    assert result["total_points"] == 35
    assert result["streak_days"] == 1
    assert result["league"]["code"] == "bronze"
    assert result["rank_delta"] is None

    again = await client.post(
        f"/api/v1/tests/attempts/{attempt['attempt_id']}/finish"
    )
    assert again.json()["points_earned"] == 35
    assert again.json()["total_points"] == 35

    async with db.session() as session:
        events = await session.scalar(
            select(func.count()).select_from(RatingEvent)
        )
    assert events == 1

    rating = (await client.get("/api/v1/tests/rating/me")).json()
    assert rating["total_points"] == 35
    assert rating["tests_completed"] == 1
    assert rating["tests_today"] == 1
    assert rating["daily_goal"] == 10
    assert rating["streak_days"] == 1
    assert rating["league_rank"] == 1


async def test_streak_multiplier_and_same_day_bonus(client, db) -> None:
    today = datetime.now(timezone.utc).date()
    async with db.session() as session:
        session.add(
            UserRating(
                user_id=TEST_USER_ID,
                total_points=0,
                tests_completed=0,
                correct_answers=0,
                best_accuracy=0,
                current_streak=2,
                longest_streak=2,
                last_played_on=today - timedelta(days=1),
            )
        )

    first = await _start(client)
    await _answer_all(client, db, first, [True] * 8 + [False] * 2)
    result = (
        await client.post(
            f"/api/v1/tests/attempts/{first['attempt_id']}/finish"
        )
    ).json()

    assert result["correct_count"] == 8
    assert result["points_earned"] == 34
    assert result["points_breakdown"]["multiplier"] == 1.1
    assert result["streak_days"] == 3
    assert result["total_points"] == 34

    languages = (await client.get("/api/v1/tests/languages")).json()
    python = next(item for item in languages if item["slug"] == "python")
    assert python["best_correct"] == 8
    assert python["best_total"] == 10
    assert python["attempts_count"] == 1

    second = await _start(client)
    await _answer_all(client, db, second, [True] * 10)
    second_result = (
        await client.post(
            f"/api/v1/tests/attempts/{second['attempt_id']}/finish"
        )
    ).json()

    assert second_result["points_breakdown"]["first_of_day"] == 0
    assert second_result["points_earned"] == 17
    assert second_result["total_points"] == 51
    assert second_result["streak_days"] == 3


async def test_empty_attempt_earns_nothing(client, db) -> None:
    attempt = await _start(client)
    result = (
        await client.post(
            f"/api/v1/tests/attempts/{attempt['attempt_id']}/finish"
        )
    ).json()

    assert result["points_earned"] == 0
    assert result["total_points"] == 0
    async with db.session() as session:
        events = await session.scalar(
            select(func.count()).select_from(RatingEvent)
        )
        rating = await session.get(UserRating, TEST_USER_ID)
    assert events == 0
    assert rating is None

    me = (await client.get("/api/v1/tests/rating/me")).json()
    assert me["total_points"] == 0
    assert me["tests_today"] == 0


async def test_test_of_the_day_is_stable(client) -> None:
    first = await _start(client, "java")
    second = await _start(client, "java")

    first_ids = [question["id"] for question in first["questions"]]
    second_ids = [question["id"] for question in second["questions"]]
    assert first_ids == second_ids


async def test_expired_streak_is_not_shown(client, db) -> None:
    old_day = datetime.now(timezone.utc).date() - timedelta(days=5)
    async with db.session() as session:
        session.add(
            UserRating(
                user_id=TEST_USER_ID,
                total_points=120,
                tests_completed=3,
                correct_answers=20,
                best_accuracy=80,
                current_streak=5,
                longest_streak=5,
                last_played_on=old_day,
            )
        )

    me = (await client.get("/api/v1/tests/rating/me")).json()
    assert me["streak_days"] == 0
    assert me["streak_multiplier"] == 1.0
    assert me["total_points"] == 120


async def test_rank_delta_against_yesterday(client, db) -> None:
    now = datetime.now(timezone.utc)
    yesterday = now - timedelta(days=1)
    week_start = week_start_for(now)

    async with db.session() as session:
        language = await session.scalar(select(LanguageModel))
        test_set = await session.scalar(select(SetModel))
        assert language is not None and test_set is not None

        session.add(User(id=RIVAL_USER_ID, display_name="Rival", profile={}))

        old_attempt = AttemptModel(
            user_id=TEST_USER_ID,
            language_id=language.id,
            test_set_id=test_set.id,
            status="finished",
            correct_count=4,
            answered_count=10,
            total_count=10,
            finished_at=yesterday,
        )
        rival_attempt = AttemptModel(
            user_id=RIVAL_USER_ID,
            language_id=language.id,
            test_set_id=test_set.id,
            status="finished",
            correct_count=5,
            answered_count=10,
            total_count=10,
            finished_at=yesterday,
        )
        session.add_all([old_attempt, rival_attempt])
        await session.flush()

        group = LeagueGroup(
            week_start=week_start,
            league="bronze",
            slot=1,
        )
        session.add(group)
        await session.flush()
        session.add_all(
            [
                LeagueMember(
                    group_id=group.id,
                    user_id=TEST_USER_ID,
                    week_start=week_start,
                    points=40,
                ),
                LeagueMember(
                    group_id=group.id,
                    user_id=RIVAL_USER_ID,
                    week_start=week_start,
                    points=50,
                ),
            ]
        )

        session.add_all(
            [
                RatingEvent(
                    user_id=TEST_USER_ID,
                    attempt_id=old_attempt.id,
                    language_id=language.id,
                    test_set_id=test_set.id,
                    source="test",
                    week_start=week_start,
                    points=40,
                    correct_points=8,
                    completion_bonus=10,
                    daily_bonus=5,
                    streak_multiplier_bp=100,
                    streak_days=1,
                    correct_count=4,
                    total_count=10,
                    created_at=yesterday,
                ),
                RatingEvent(
                    user_id=RIVAL_USER_ID,
                    attempt_id=rival_attempt.id,
                    language_id=language.id,
                    test_set_id=test_set.id,
                    source="test",
                    week_start=week_start,
                    points=50,
                    correct_points=30,
                    completion_bonus=10,
                    daily_bonus=5,
                    streak_multiplier_bp=100,
                    streak_days=1,
                    correct_count=5,
                    total_count=10,
                    created_at=yesterday,
                ),
                UserRating(
                    user_id=TEST_USER_ID,
                    total_points=40,
                    tests_completed=1,
                    correct_answers=4,
                    best_accuracy=40,
                    current_streak=1,
                    longest_streak=1,
                    last_played_on=yesterday.date(),
                ),
                UserRating(
                    user_id=RIVAL_USER_ID,
                    total_points=50,
                    tests_completed=1,
                    correct_answers=5,
                    best_accuracy=50,
                    current_streak=1,
                    longest_streak=1,
                    last_played_on=yesterday.date(),
                ),
            ]
        )

    attempt = await _start(client)
    await _answer_all(client, db, attempt, [True] * 10)
    result = (
        await client.post(
            f"/api/v1/tests/attempts/{attempt['attempt_id']}/finish"
        )
    ).json()

    assert result["total_points"] == 75
    assert result["streak_days"] == 2
    assert result["league_rank"] == 1
    assert result["rank_delta"] == 1

    me = (await client.get("/api/v1/tests/rating/me")).json()
    assert me["total_points"] == 75
    assert me["league_rank"] == 1
    assert me["rank_delta"] == 1

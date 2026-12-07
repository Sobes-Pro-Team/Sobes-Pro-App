import argparse
import asyncio
import json
from pathlib import Path

from sqlalchemy import delete, select

from app.core.db.connection import Database, database
from app.core.db.models import (
    TestAttempt,
    TestAttemptAnswer,
    TestLanguage,
    TestQuestion,
    TestSet,
)
from app.core.db.rating_models import (
    LeagueGroup,
    LeagueMember,
    RatingEvent,
    UserLeagueState,
    UserRating,
)
from app.core.db.pro_interest_models import ProInterest


DATA_FILE = Path(__file__).parent / "data" / "tests.json"


async def seed_test_catalog(database: Database, *, reset: bool = False) -> None:
    async with database.session() as session:
        if reset:
            await session.execute(delete(LeagueMember))
            await session.execute(delete(LeagueGroup))
            await session.execute(delete(UserLeagueState))
            await session.execute(delete(ProInterest))
            await session.execute(delete(RatingEvent))
            await session.execute(delete(UserRating))
            await session.execute(delete(TestAttemptAnswer))
            await session.execute(delete(TestAttempt))
            await session.execute(delete(TestQuestion))
            await session.execute(delete(TestSet))
            await session.execute(delete(TestLanguage))

        payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        for language_index, language_data in enumerate(payload["languages"]):
            language = await session.scalar(
                select(TestLanguage).where(
                    TestLanguage.slug == language_data["slug"]
                )
            )
            if language is None:
                language = TestLanguage(slug=language_data["slug"])
                session.add(language)
            language.title = language_data["title"]
            language.icon = language_data.get("icon", "")
            language.position = language_index
            await session.flush()

            existing_sets = (
                await session.scalars(
                    select(TestSet)
                    .where(TestSet.language_id == language.id)
                    .order_by(TestSet.position)
                )
            ).all()
            sets_by_position = {item.position: item for item in existing_sets}

            for set_index, set_data in enumerate(language_data["test_sets"]):
                test_set = sets_by_position.get(set_index)
                if test_set is None:
                    difficulty = set_data.get("difficulty") or _difficulty_for(
                        set_index
                    )
                    test_set = TestSet(
                        language_id=language.id,
                        title=set_data.get("title") or f"Тест {set_index + 1}",
                        difficulty=difficulty,
                        position=set_index,
                    )
                    session.add(test_set)
                    await session.flush()
                else:
                    test_set.title = set_data.get("title") or test_set.title

                questions = (
                    await session.scalars(
                        select(TestQuestion)
                        .where(TestQuestion.test_set_id == test_set.id)
                        .order_by(TestQuestion.position)
                    )
                ).all()
                questions_by_position = {
                    item.position: item for item in questions
                }
                for question_index, question_data in enumerate(
                    set_data["questions"]
                ):
                    question = questions_by_position.get(question_index)
                    if question is None:
                        question = TestQuestion(
                            test_set_id=test_set.id,
                            position=question_index,
                        )
                        session.add(question)
                    text = question_data["question"]
                    options = question_data["options"]
                    correct_index = int(question_data["correct_index"])
                    explanation = question_data.get("explanation")
                    if (
                        question.text != text
                        or list(question.options or []) != options
                        or question.correct_index != correct_index
                        or question.explanation != explanation
                    ):
                        question.text = text
                        question.options = options
                        question.correct_index = correct_index
                        question.explanation = explanation


def _difficulty_for(set_index: int) -> str:
    if set_index < 10:
        return "easy"
    if set_index < 20:
        return "medium"
    return "hard"



async def _main() -> None:
    parser = argparse.ArgumentParser(description="Seed test catalog")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing tests and reload tests.json",
    )
    args = parser.parse_args()

    await database.start()
    await seed_test_catalog(database, reset=args.reset)
    await database.stop()
    print("Test catalog seeded")


if __name__ == "__main__":
    asyncio.run(_main())

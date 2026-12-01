#!/usr/bin/env python3
"""Populate the current demo league with 19 rivals for UI previews."""

import asyncio
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault(
    "DATABASE_URL", f"sqlite+aiosqlite:///{ROOT}/backend/dev.db"
)
os.environ.setdefault("DEMO_MODE", "true")

from sqlalchemy import delete, func, select  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.db.connection import database  # noqa: E402
from app.core.db.models import TestAttempt, TestLanguage, TestSet, User  # noqa: E402
from app.core.db.rating_models import (  # noqa: E402
    LeagueGroup,
    LeagueMember,
    UserLeagueState,
    UserRating,
)
from app.modules.auth.demo import DEMO_USER_ID, ensure_demo_user  # noqa: E402
from app.modules.rating.weeks import week_start_for  # noqa: E402


RIVALS = [
    ("dev_olga", 412),
    ("pavel_py", 388),
    ("lena_qa", 351),
    ("kate_dev", 322),
    ("max_js", 301),
    ("ivan_c", 290),
    ("dima", 60),
    ("alex", 31),
    ("sasha", 270),
    ("olga", 250),
    ("misha", 230),
    ("nina", 210),
    ("vlad", 190),
    ("rita", 170),
    ("timur", 150),
    ("sonya", 130),
    ("gleb", 110),
    ("yulia", 90),
    ("anton", 70),
]


async def main() -> None:
    if settings.environment.lower() == "production" and os.environ.get("ALLOW_DEMO_SEED") != "1":
        print("Refusing to seed demo league in production. Set ALLOW_DEMO_SEED=1 to override.")
        return
    await database.start()
    try:
        demo = await ensure_demo_user(database)
        now = datetime.now(timezone.utc)
        week_start = week_start_for(now)
        async with database.session() as session:
            demo_user = await session.get(User, demo.id)
            if demo_user is None:
                raise RuntimeError("Demo user is missing")
            demo_user.display_name = "code_anna"
            demo_user.profile = {
                **(demo_user.profile or {}),
                "demo": True,
            }
            demo_state = await session.get(UserLeagueState, demo.id)
            if demo_state is None:
                demo_state = UserLeagueState(user_id=demo.id)
                session.add(demo_state)
            demo_state.league = "silver"
            demo_state.opt_out = False

            demo_rating = await session.get(UserRating, demo.id)
            if demo_rating is None:
                session.add(
                    UserRating(
                        user_id=demo.id,
                        total_points=412,
                        tests_completed=4,
                        correct_answers=32,
                        best_accuracy=90,
                        current_streak=3,
                        longest_streak=3,
                    )
                )
            else:
                demo_rating.total_points = max(demo_rating.total_points, 412)
                demo_rating.tests_completed = max(
                    demo_rating.tests_completed, 12
                )
                demo_rating.current_streak = max(
                    demo_rating.current_streak, 3
                )
                demo_rating.longest_streak = max(
                    demo_rating.longest_streak, 3
                )
                demo_rating.last_played_on = now.date()

            for slug, correct in (("python", 9), ("java", 4), ("cpp", 3)):
                language = await session.scalar(
                    select(TestLanguage).where(TestLanguage.slug == slug)
                )
                if language is None:
                    continue
                test_set = await session.scalar(
                    select(TestSet)
                    .where(TestSet.language_id == language.id)
                    .order_by(TestSet.position)
                )
                if test_set is None:
                    continue
                best = await session.scalar(
                    select(func.max(TestAttempt.correct_count)).where(
                        TestAttempt.user_id == demo.id,
                        TestAttempt.language_id == language.id,
                        TestAttempt.status == "finished",
                    )
                )
                if int(best or 0) < correct:
                    session.add(
                        TestAttempt(
                            user_id=demo.id,
                            language_id=language.id,
                            test_set_id=test_set.id,
                            status="finished",
                            correct_count=correct,
                            answered_count=10,
                            total_count=10,
                            finished_at=now,
                        )
                    )

            await session.execute(
                delete(LeagueMember).where(
                    LeagueMember.user_id == demo.id,
                    LeagueMember.week_start == week_start,
                )
            )
            group = await session.scalar(
                select(LeagueGroup).where(
                    LeagueGroup.week_start == week_start,
                    LeagueGroup.league == "silver",
                    LeagueGroup.slot == 1,
                )
            )
            if group is None:
                group = LeagueGroup(
                    week_start=week_start, league="silver", slot=1
                )
                session.add(group)
                await session.flush()
            else:
                await session.execute(
                    delete(LeagueMember).where(
                        LeagueMember.group_id == group.id
                    )
                )

            members = [(demo.id, 280)]
            for index, (name, points) in enumerate(RIVALS, start=1):
                user_id = UUID(f"00000000-0000-0000-0000-{1000 + index:012d}")
                user = await session.get(User, user_id)
                if user is None:
                    user = User(
                        id=user_id,
                        display_name=name,
                        profile={"demo_rival": True},
                    )
                    session.add(user)
                else:
                    user.display_name = name
                rating = await session.get(UserRating, user_id)
                if rating is None:
                    session.add(
                        UserRating(
                            user_id=user_id,
                            total_points=points,
                            tests_completed=2,
                            correct_answers=10,
                            best_accuracy=90,
                        )
                    )
                else:
                    rating.total_points = points
                state = await session.get(UserLeagueState, user_id)
                if state is None:
                    session.add(
                        UserLeagueState(user_id=user_id, league="silver")
                    )
                else:
                    state.league = "silver"
                    state.opt_out = False
                members.append((user_id, points))

            for user_id, points in members:
                session.add(
                    LeagueMember(
                        group_id=group.id,
                        user_id=user_id,
                        week_start=week_start,
                        points=points,
                    )
                )
        print("Demo league seeded for", week_start)
    finally:
        await database.stop()


if __name__ == "__main__":
    asyncio.run(main())

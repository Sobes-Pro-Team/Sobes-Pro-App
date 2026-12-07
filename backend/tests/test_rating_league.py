from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import func, select

from app.core.db.models import User
from app.core.db.rating_models import LeagueGroup, LeagueMember
from app.modules.rating.weeks import week_start_for

TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


async def _rival(session, name: str) -> User:
    user = User(id=uuid4(), display_name=name, profile={})
    session.add(user)
    await session.flush()
    return user


async def _previous_group(db, members: list[tuple[User, int]], league: str) -> None:
    now = datetime.now(timezone.utc)
    week_start = week_start_for(now - timedelta(days=7))
    async with db.session() as session:
        group = LeagueGroup(week_start=week_start, league=league, slot=1)
        session.add(group)
        await session.flush()
        for user, points in members:
            session.add(
                LeagueMember(
                    group_id=group.id,
                    user_id=user.id,
                    week_start=week_start,
                    points=points,
                )
            )


async def test_league_overview_creates_group(client) -> None:
    response = await client.get("/api/v1/rating/league")
    assert response.status_code == 200
    payload = response.json()
    assert payload["league"]["code"] == "bronze"
    assert payload["group"]["size"] == 1
    assert payload["me"]["rank"] == 1
    assert len(payload["entries"]) == 1
    assert payload["entries"][0]["is_me"] is True
    assert payload["intro"] is None


async def test_promotion_and_intro(client, db) -> None:
    async with db.session() as session:
        rivals = [await _rival(session, f"rival-{index}") for index in range(5)]
    await _previous_group(
        db,
        [(await _user(db, TEST_USER_ID), 100)]
        + [(user, 90 - index * 10) for index, user in enumerate(rivals)],
        "bronze",
    )

    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["league"]["code"] == "silver"
    assert payload["intro"]["type"] == "promoted"
    assert payload["intro"]["points"] == 100
    assert payload["intro"]["rank"] == 1
    assert payload["intro"]["league"]["code"] == "silver"

    await client.post("/api/v1/rating/intro-seen")
    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["intro"] is None


async def test_demotion_and_intro(client, db) -> None:
    async with db.session() as session:
        rivals = [await _rival(session, f"rival-{index}") for index in range(7)]
    await _previous_group(
        db,
        [(await _user(db, TEST_USER_ID), 10)]
        + [(user, 100 - index * 5) for index, user in enumerate(rivals)],
        "silver",
    )

    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["league"]["code"] == "bronze"
    assert payload["intro"]["type"] == "demoted"
    assert payload["intro"]["points"] == 10
    assert payload["intro"]["rank"] == 8


async def test_group_is_capped_at_20(client, db) -> None:
    now = datetime.now(timezone.utc)
    week_start = week_start_for(now)
    async with db.session() as session:
        group = LeagueGroup(week_start=week_start, league="bronze", slot=1)
        session.add(group)
        await session.flush()
        for index in range(20):
            user = await _rival(session, f"full-{index}")
            session.add(
                LeagueMember(
                    group_id=group.id,
                    user_id=user.id,
                    week_start=week_start,
                    points=index,
                )
            )

    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["group"]["size"] == 1
    async with db.session() as session:
        groups = await session.scalar(
            select(func.count())
            .select_from(LeagueGroup)
            .where(LeagueGroup.week_start == week_start)
        )
    assert groups == 2


async def test_opt_out_hides_league(client, db) -> None:
    await client.get("/api/v1/rating/league")
    await client.patch("/api/v1/rating/opt-out", json={"opt_out": True})
    async with db.session() as session:
        member = await session.scalar(
            select(LeagueMember).where(LeagueMember.user_id == TEST_USER_ID)
        )
    assert member is None
    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["opt_out"] is True
    assert payload["me"] is None

    await client.patch("/api/v1/rating/opt-out", json={"opt_out": False})
    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["opt_out"] is False
    assert payload["me"]["rank"] == 1


async def test_promotion_requires_fifty_points(client, db) -> None:
    async with db.session() as session:
        rivals = [await _rival(session, f"low-{index}") for index in range(5)]
    await _previous_group(
        db,
        [(await _user(db, TEST_USER_ID), 49)]
        + [(user, 40 - index * 5) for index, user in enumerate(rivals)],
        "silver",
    )

    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["league"]["code"] == "silver"
    assert payload["intro"] is None


async def test_bronze_does_not_demote(client, db) -> None:
    async with db.session() as session:
        rivals = [await _rival(session, f"top-{index}") for index in range(5)]
    await _previous_group(
        db,
        [(await _user(db, TEST_USER_ID), 5)]
        + [(user, 100 - index * 5) for index, user in enumerate(rivals)],
        "bronze",
    )

    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["league"]["code"] == "bronze"
    assert payload["intro"] is None


async def test_diamond_does_not_promote(client, db) -> None:
    async with db.session() as session:
        rival = await _rival(session, "diamond-rival")
    await _previous_group(
        db,
        [(await _user(db, TEST_USER_ID), 100), (rival, 50)],
        "diamond",
    )

    payload = (await client.get("/api/v1/rating/league")).json()
    assert payload["league"]["code"] == "diamond"
    assert payload["intro"] is None


async def _user(db, user_id: UUID) -> User:
    async with db.session() as session:
        user = await session.get(User, user_id)
        assert user is not None
        return user

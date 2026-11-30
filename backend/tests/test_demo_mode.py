from uuid import UUID

from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from app.core.config import settings
from app.core.db.models import TestQuestion as QuestionModel
from app.core.db.models import User
from app.main import app
from app.modules.auth.demo import DEMO_USER_ID


async def test_demo_mode_returns_shared_guest(db) -> None:
    previous = settings.demo_mode
    settings.demo_mode = True
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(
            transport=transport, base_url="http://test"
        ) as first, AsyncClient(
            transport=transport, base_url="http://test"
        ) as second:
            me = await first.get("/api/v1/auth/me")
            assert me.status_code == 200
            payload = me.json()
            assert payload["id"] == str(DEMO_USER_ID)
            assert payload["profile"]["demo"] is True

            again = await second.get("/api/v1/auth/me")
            assert again.json()["id"] == payload["id"]

            profile = await first.get("/api/v1/profile")
            assert profile.status_code == 200
            rating = await first.get("/api/v1/tests/rating/me")
            assert rating.status_code == 200

        async with db.session() as session:
            count = await session.scalar(
                select(func.count())
                .select_from(User)
                .where(User.id == DEMO_USER_ID)
            )
        assert count == 1
    finally:
        settings.demo_mode = previous


async def test_demo_user_can_finish_test(db) -> None:
    previous = settings.demo_mode
    settings.demo_mode = True
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(
            transport=transport, base_url="http://test"
        ) as demo:
            attempt = (
                await demo.post(
                    "/api/v1/tests/attempts",
                    json={"language": "python"},
                )
            ).json()
            for question in attempt["questions"]:
                async with db.session() as session:
                    row = await session.get(
                        QuestionModel, UUID(question["id"])
                    )
                    assert row is not None
                    correct_index = row.correct_index
                response = await demo.post(
                    f"/api/v1/tests/attempts/{attempt['attempt_id']}/answers",
                    json={
                        "question_id": question["id"],
                        "selected_index": correct_index,
                    },
                )
                assert response.status_code == 200

            result = await demo.post(
                f"/api/v1/tests/attempts/{attempt['attempt_id']}/finish"
            )
            assert result.status_code == 200
            assert result.json()["points_earned"] > 0
    finally:
        settings.demo_mode = previous


async def test_demo_mode_off_requires_login(db) -> None:
    previous = settings.demo_mode
    settings.demo_mode = False
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401
    finally:
        settings.demo_mode = previous

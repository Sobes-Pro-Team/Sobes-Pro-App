from datetime import datetime, timezone
from uuid import UUID

from app.core.config import settings
from app.core.db.models import User
from app.core.db.pro_interest_models import ProInterest

TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000001")
DEMO_USER_ID = UUID("00000000-0000-0000-0000-0000000000d0")


async def test_click_summary_and_demo_exclusion(client, db) -> None:
    summary = await client.get("/api/v1/pro-interest/summary")
    assert summary.status_code == 200
    assert summary.json() == {
        "users": 0,
        "clicks": 0,
        "clicked": False,
        "my_clicks": 0,
    }

    first = await client.post(
        "/api/v1/pro-interest/click", json={"source": "profile_card"}
    )
    assert first.status_code == 200
    assert first.json()["users"] == 1
    assert first.json()["clicks"] == 1
    assert first.json()["clicked"] is True

    second = await client.post(
        "/api/v1/pro-interest/click", json={"source": "profile_card"}
    )
    assert second.json()["users"] == 1
    assert second.json()["clicks"] == 2
    assert second.json()["my_clicks"] == 2

    async with db.session() as session:
        session.add(
            User(
                id=DEMO_USER_ID,
                display_name="Демо",
                profile={"demo": True},
            )
        )
        session.add(
            ProInterest(
                user_id=DEMO_USER_ID,
                campaign="pro",
                clicks=5,
                first_clicked_at=datetime.now(timezone.utc),
                last_clicked_at=datetime.now(timezone.utc),
                last_source="profile_card",
            )
        )

    summary = await client.get("/api/v1/pro-interest/summary")
    assert summary.json()["users"] == 1
    assert summary.json()["clicks"] == 2


async def test_admin_access_and_csv(client, db) -> None:
    previous = settings.admin_user_ids
    try:
        settings.admin_user_ids = ""
        hidden = await client.get("/api/v1/admin/pro-interest")
        assert hidden.status_code == 404

        settings.admin_user_ids = str(TEST_USER_ID)
        await client.post(
            "/api/v1/pro-interest/click", json={"source": "profile_card"}
        )
        admin = await client.get("/api/v1/admin/pro-interest")
        assert admin.status_code == 200
        rows = admin.json()
        assert len(rows) == 1
        assert rows[0]["user_id"] == str(TEST_USER_ID)
        assert rows[0]["clicks"] == 1

        csv_response = await client.get("/api/v1/admin/pro-interest.csv")
        assert csv_response.status_code == 200
        assert "text/csv" in csv_response.headers["content-type"]
        assert "user_id,display_name" in csv_response.text
        assert str(TEST_USER_ID) in csv_response.text
    finally:
        settings.admin_user_ids = previous

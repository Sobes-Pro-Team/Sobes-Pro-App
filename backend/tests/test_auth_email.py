import httpx
from httpx import ASGITransport, AsyncClient

from app.main import app


async def _client(db) -> AsyncClient:
    app.state.http = httpx.AsyncClient()
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_register_login_and_onboarding(db) -> None:
    client = await _client(db)
    try:
        registered = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "Anna@Mail.ru",
                "password": "Secret123",
                "accept_consent": True,
                "consent_version": "2026-12",
            },
        )
        assert registered.status_code == 200
        user = registered.json()
        assert user["display_name"] == "anna"
        assert user["profile"].get("onboarded") is not True
        assert user["email_verified"] is False
        assert user["has_password"] is True
        assert user["consent_accepted"] is True

        me = await client.get("/api/v1/auth/me")
        assert me.status_code == 200
        assert me.json()["id"] == user["id"]

        onboarding = await client.post(
            "/api/v1/auth/onboarding",
            json={
                "nickname": "code_anna",
                "direction": "QA",
                "grade": "Middle",
            },
        )
        assert onboarding.status_code == 200
        updated = onboarding.json()
        assert updated["display_name"] == "code_anna"
        assert updated["profile"]["direction"] == "QA"
        assert updated["profile"]["grade"] == "Middle"
        assert updated["profile"]["onboarded"] is True

        await client.post("/api/v1/auth/logout")
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": "anna@mail.ru", "password": "Secret123"},
        )
        assert login.status_code == 200
        assert login.json()["id"] == user["id"]
    finally:
        await client.aclose()
        await app.state.http.aclose()


async def test_register_rejects_duplicate_and_bad_password(db) -> None:
    client = await _client(db)
    try:
        body = {
            "email": "duplicate@mail.ru",
            "password": "Secret123",
            "accept_consent": True,
            "consent_version": "2026-12",
        }
        assert (await client.post("/api/v1/auth/register", json=body)).status_code == 200
        duplicate = await client.post("/api/v1/auth/register", json=body)
        assert duplicate.status_code == 409
        assert duplicate.json()["detail"]["code"] == "email_exists"

        weak = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "weak@mail.ru",
                "password": "password",
                "accept_consent": True,
                "consent_version": "2026-12",
            },
        )
        assert weak.status_code == 422
        assert weak.json()["detail"]["code"] == "invalid_password"

        no_consent = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "noconsent@mail.ru",
                "password": "Secret123",
                "accept_consent": False,
                "consent_version": "2026-12",
            },
        )
        assert no_consent.status_code == 422
        assert no_consent.json()["detail"]["code"] == "consent_required"

        wrong = await client.post(
            "/api/v1/auth/login",
            json={"email": "duplicate@mail.ru", "password": "Wrong123"},
        )
        assert wrong.status_code == 401
        assert wrong.json()["detail"]["code"] == "invalid_credentials"
    finally:
        await client.aclose()
        await app.state.http.aclose()

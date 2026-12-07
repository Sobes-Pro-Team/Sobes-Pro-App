import re

import httpx
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.main import app
from app.modules.auth.repository import AuthRepository
from app.modules.auth.service import AuthService
from app.modules.auth.deps import get_auth_service
from app.core.db.connection import database


class FakeSender:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str, str]] = []

    async def send(self, to: str, subject: str, text: str, html: str | None = None) -> None:
        self.messages.append((to, subject, text))

    def token(self) -> str:
        match = re.search(r"token=([A-Za-z0-9_\-]+)", self.messages[-1][2])
        assert match is not None
        return match.group(1)


async def _client(db) -> tuple[AsyncClient, FakeSender]:
    settings.demo_mode = False
    sender = FakeSender()
    app.state.http = httpx.AsyncClient()
    service = AuthService(settings, app.state.http, AuthRepository(database), sender)
    app.dependency_overrides[get_auth_service] = lambda: service
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    return client, sender


async def _close(client: AsyncClient) -> None:
    app.dependency_overrides.pop(get_auth_service, None)
    await client.aclose()
    await app.state.http.aclose()


async def _register(client: AsyncClient, email: str, password: str = "Secret123") -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "accept_consent": True,
            "consent_version": settings.consent_version,
        },
    )
    assert response.status_code == 200


async def test_verify_email_and_resend(db) -> None:
    client, sender = await _client(db)
    try:
        await _register(client, "verify@mail.ru")
        assert "подтвердите" in sender.messages[-1][1].lower()
        token = sender.token()

        verified = await client.get(
            f"/api/v1/auth/email/verify?token={token}", follow_redirects=False
        )
        assert verified.status_code == 307
        assert verified.headers["location"].endswith("?email_verified=1")

        me = await client.get("/api/v1/auth/me")
        assert me.json()["email_verified"] is True

        resend = await client.post("/api/v1/auth/email/resend")
        assert resend.status_code == 409
        assert resend.json()["detail"]["code"] == "already_verified"
    finally:
        await _close(client)


async def test_forgot_reset_and_change_password(db) -> None:
    client, sender = await _client(db)
    try:
        await _register(client, "reset@mail.ru")
        await client.post("/api/v1/auth/logout")

        before_forgot = len(sender.messages)
        unknown = await client.post(
            "/api/v1/auth/password/forgot", json={"email": "nobody@mail.ru"}
        )
        assert unknown.status_code == 204
        assert len(sender.messages) == before_forgot

        forgot = await client.post(
            "/api/v1/auth/password/forgot", json={"email": "reset@mail.ru"}
        )
        assert forgot.status_code == 204
        reset = await client.post(
            "/api/v1/auth/password/reset",
            json={"token": sender.token(), "new_password": "NewSecret123"},
        )
        assert reset.status_code == 204

        old = await client.post(
            "/api/v1/auth/login",
            json={"email": "reset@mail.ru", "password": "Secret123"},
        )
        assert old.status_code == 401
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": "reset@mail.ru", "password": "NewSecret123"},
        )
        assert login.status_code == 200
        assert login.json()["email_verified"] is True

        wrong = await client.post(
            "/api/v1/auth/password/change",
            json={"current_password": "Nope1234", "new_password": "Other1234"},
        )
        assert wrong.status_code == 401
        changed = await client.post(
            "/api/v1/auth/password/change",
            json={"current_password": "NewSecret123", "new_password": "Other1234"},
        )
        assert changed.status_code == 204

        me = await client.get("/api/v1/auth/me")
        assert me.status_code == 200
        revoked = await client.post("/api/v1/auth/sessions/revoke-all")
        assert revoked.status_code == 204
        assert (await client.get("/api/v1/auth/me")).status_code == 401
    finally:
        await _close(client)


async def test_consent_and_account_delete(db) -> None:
    client, _sender = await _client(db)
    try:
        await _register(client, "delete@mail.ru")

        bad_version = await client.post(
            "/api/v1/auth/consent",
            json={"version": "1999-01", "accepted": True},
        )
        assert bad_version.status_code == 422
        rejected = await client.post(
            "/api/v1/auth/consent",
            json={"version": settings.consent_version, "accepted": False},
        )
        assert rejected.status_code == 422
        accepted = await client.post(
            "/api/v1/auth/consent",
            json={"version": settings.consent_version, "accepted": True},
        )
        assert accepted.status_code == 200
        assert accepted.json()["consent_accepted"] is True

        wrong_confirm = await client.request(
            "DELETE",
            "/api/v1/auth/account",
            json={"confirm": "NO", "password": "Secret123"},
        )
        assert wrong_confirm.status_code == 422
        wrong_password = await client.request(
            "DELETE",
            "/api/v1/auth/account",
            json={"confirm": "УДАЛИТЬ", "password": "Wrong123"},
        )
        assert wrong_password.status_code == 401
        deleted = await client.request(
            "DELETE",
            "/api/v1/auth/account",
            json={"confirm": "УДАЛИТЬ", "password": "Secret123"},
        )
        assert deleted.status_code == 204
        assert (await client.get("/api/v1/auth/me")).status_code == 401
    finally:
        await _close(client)

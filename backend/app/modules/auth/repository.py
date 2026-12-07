from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select, update

from app.core.db.connection import Database
from app.core.db.email_token_models import EmailActionToken
from app.core.db.models import (
    AuthIdentity,
    AuthSession,
    InterviewMessage,
    InterviewSession,
    ResumeCheck,
    ResumeMessage,
    TestAttempt,
    TestAttemptAnswer,
    User,
)
from app.core.db.rating_models import RatingEvent


class AuthRepository:
    def __init__(self, database: Database) -> None:
        self._db = database

    async def get_user(self, user_id: UUID) -> User | None:
        async with self._db.session() as session:
            return await session.get(User, user_id)

    async def list_identities(self, user_id: UUID) -> list[AuthIdentity]:
        async with self._db.session() as session:
            rows = await session.scalars(
                select(AuthIdentity)
                .where(AuthIdentity.user_id == user_id)
                .order_by(AuthIdentity.created_at)
            )
            return list(rows.all())

    async def get_identity(
        self,
        provider: str,
        provider_user_id: str,
    ) -> AuthIdentity | None:
        async with self._db.session() as session:
            return await session.scalar(
                select(AuthIdentity).where(
                    AuthIdentity.provider == provider,
                    AuthIdentity.provider_user_id == provider_user_id,
                )
            )

    async def get_or_create_identity(
        self,
        provider: str,
        provider_user_id: str,
        data: dict[str, Any],
    ) -> tuple[User, AuthIdentity]:
        async with self._db.session() as session:
            identity = await session.scalar(
                select(AuthIdentity).where(
                    AuthIdentity.provider == provider,
                    AuthIdentity.provider_user_id == provider_user_id,
                )
            )

            if identity is not None:
                self._apply_identity(identity, data)
                user = await session.get(User, identity.user_id)
                if user is None:
                    raise RuntimeError("Identity points to a missing user")
                if not user.display_name and data.get("display_name"):
                    user.display_name = data["display_name"]
                if not user.avatar_url and data.get("avatar_url"):
                    user.avatar_url = data["avatar_url"]
                await session.flush()
                return user, identity

            user = User(
                display_name=data.get("display_name") or "",
                avatar_url=data.get("avatar_url"),
                profile={},
            )
            session.add(user)
            await session.flush()

            identity = AuthIdentity(
                user_id=user.id,
                provider=provider,
                provider_user_id=provider_user_id,
                raw=data.get("raw") or {},
            )
            self._apply_identity(identity, data)
            session.add(identity)
            await session.flush()
            return user, identity

    async def create_password_identity(
        self,
        email: str,
        password_hash: str,
    ) -> tuple[User, AuthIdentity] | None:
        async with self._db.session() as session:
            existing = await session.scalar(
                select(AuthIdentity).where(
                    AuthIdentity.provider == "password",
                    AuthIdentity.provider_user_id == email,
                )
            )
            if existing is not None:
                return None

            display_name = email.split("@", 1)[0][:120] or "Пользователь"
            user = User(display_name=display_name, profile={})
            session.add(user)
            await session.flush()

            identity = AuthIdentity(
                user_id=user.id,
                provider="password",
                provider_user_id=email,
                email=email,
                password_hash=password_hash,
                raw={},
            )
            session.add(identity)
            await session.flush()
            return user, identity

    async def update_profile(
        self,
        user_id: UUID,
        *,
        display_name: str | None = None,
        avatar_url: str | None = None,
        profile: dict[str, Any] | None = None,
    ) -> User | None:
        async with self._db.session() as session:
            user = await session.get(User, user_id)
            if user is None:
                return None
            if display_name is not None:
                user.display_name = display_name
            if avatar_url is not None:
                user.avatar_url = avatar_url
            if profile is not None:
                user.profile = {**(user.profile or {}), **profile}
            await session.flush()
            return user

    async def create_session(
        self,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
        user_agent: str | None,
        ip: str | None,
    ) -> AuthSession:
        async with self._db.session() as session:
            row = AuthSession(
                user_id=user_id,
                token_hash=token_hash,
                expires_at=expires_at,
                user_agent=user_agent,
                ip=ip,
            )
            session.add(row)
            await session.flush()
            return row

    async def get_session(self, token_hash: str) -> AuthSession | None:
        async with self._db.session() as session:
            return await session.scalar(
                select(AuthSession).where(AuthSession.token_hash == token_hash)
            )

    async def revoke_session(self, token_hash: str, revoked_at: datetime) -> None:
        async with self._db.session() as session:
            row = await session.scalar(
                select(AuthSession).where(AuthSession.token_hash == token_hash)
            )
            if row is not None and row.revoked_at is None:
                row.revoked_at = revoked_at
                await session.flush()

    async def revoke_all_sessions(
        self,
        user_id: UUID,
        revoked_at: datetime,
        except_token_hash: str | None = None,
    ) -> None:
        async with self._db.session() as session:
            conditions = [
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
            ]
            if except_token_hash:
                conditions.append(AuthSession.token_hash != except_token_hash)
            await session.execute(
                update(AuthSession)
                .where(*conditions)
                .values(revoked_at=revoked_at)
            )

    async def create_email_token(
        self,
        user_id: UUID,
        purpose: str,
        token_hash: str,
        expires_at: datetime,
        now: datetime,
    ) -> EmailActionToken:
        async with self._db.session() as session:
            await session.execute(
                update(EmailActionToken)
                .where(
                    EmailActionToken.user_id == user_id,
                    EmailActionToken.purpose == purpose,
                    EmailActionToken.used_at.is_(None),
                )
                .values(used_at=now)
            )
            row = EmailActionToken(
                user_id=user_id,
                purpose=purpose,
                token_hash=token_hash,
                expires_at=expires_at,
            )
            session.add(row)
            await session.flush()
            return row

    async def get_email_token(
        self,
        token_hash: str,
        purpose: str,
    ) -> EmailActionToken | None:
        async with self._db.session() as session:
            return await session.scalar(
                select(EmailActionToken).where(
                    EmailActionToken.token_hash == token_hash,
                    EmailActionToken.purpose == purpose,
                )
            )

    async def use_email_token(self, token_id: UUID, now: datetime) -> None:
        async with self._db.session() as session:
            row = await session.get(EmailActionToken, token_id)
            if row is not None:
                row.used_at = now
                await session.flush()

    async def mark_email_verified(self, user_id: UUID) -> None:
        async with self._db.session() as session:
            await session.execute(
                update(AuthIdentity)
                .where(
                    AuthIdentity.user_id == user_id,
                    AuthIdentity.provider == "password",
                )
                .values(email_verified_at=datetime.now(timezone.utc))
            )

    async def update_password_hash(self, user_id: UUID, password_hash: str) -> None:
        async with self._db.session() as session:
            identity = await session.scalar(
                select(AuthIdentity).where(
                    AuthIdentity.user_id == user_id,
                    AuthIdentity.provider == "password",
                )
            )
            if identity is None:
                raise ValueError("password identity not found")
            identity.password_hash = password_hash
            await session.flush()

    async def update_consent(
        self,
        user_id: UUID,
        version: str,
        accepted_at: datetime,
    ) -> User | None:
        async with self._db.session() as session:
            user = await session.get(User, user_id)
            if user is None:
                return None
            user.consent_version = version
            user.consent_at = accepted_at
            await session.flush()
            return user

    async def delete_account(self, user_id: UUID) -> None:
        async with self._db.session() as session:
            interview_ids = list(
                await session.scalars(
                    select(InterviewSession.id).where(
                        InterviewSession.user_id == user_id
                    )
                )
            )
            if interview_ids:
                await session.execute(
                    delete(InterviewMessage).where(
                        InterviewMessage.session_id.in_(interview_ids)
                    )
                )
            resume_ids = list(
                await session.scalars(
                    select(ResumeCheck.id).where(ResumeCheck.user_id == user_id)
                )
            )
            if resume_ids:
                await session.execute(
                    delete(ResumeMessage).where(
                        ResumeMessage.check_id.in_(resume_ids)
                    )
                )
            attempt_ids = list(
                await session.scalars(
                    select(TestAttempt.id).where(TestAttempt.user_id == user_id)
                )
            )
            if attempt_ids:
                await session.execute(
                    delete(TestAttemptAnswer).where(
                        TestAttemptAnswer.attempt_id.in_(attempt_ids)
                    )
                )
                await session.execute(
                    delete(RatingEvent).where(
                        RatingEvent.attempt_id.in_(attempt_ids)
                    )
                )
            await session.execute(
                delete(InterviewSession).where(
                    InterviewSession.user_id == user_id
                )
            )
            await session.execute(
                delete(ResumeCheck).where(ResumeCheck.user_id == user_id)
            )
            await session.execute(
                delete(TestAttempt).where(TestAttempt.user_id == user_id)
            )
            await session.execute(delete(User).where(User.id == user_id))

    @staticmethod
    def _apply_identity(identity: AuthIdentity, data: dict[str, Any]) -> None:
        identity.username = data.get("username")
        identity.display_name = data.get("display_name")
        identity.avatar_url = data.get("avatar_url")
        identity.email = data.get("email")
        identity.raw = data.get("raw") or {}
        if data.get("email_verified") and identity.email_verified_at is None:
            identity.email_verified_at = datetime.now(timezone.utc)

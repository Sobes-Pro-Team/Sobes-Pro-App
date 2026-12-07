import hashlib
import json
import logging
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import httpx
from fastapi import Request, Response

from app.core.config import Settings
from app.core.db.models import User
from app.modules.auth.emails import reset_password_email, verification_email
from app.modules.auth.errors import AuthError
from app.modules.auth.password import (
    hash_password,
    password_problem,
    verify_password,
)
from app.modules.auth.providers.google import (
    GOOGLE_JWKS_URL,
    verify_google_id_token,
)
from app.modules.auth.providers.jwks import JwksCache
from app.modules.auth.providers.telegram import (
    TELEGRAM_JWKS_URL,
    TELEGRAM_STATE_COOKIE,
    build_auth_url,
    decode_state,
    encode_state,
    exchange_code,
    pkce_pair,
    verify_telegram_id_token,
)
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import IdentityOut, UserOut
from app.modules.auth.token_helpers import (
    hash_email_token,
    new_email_token,
    reset_url,
    verification_url,
)
from app.modules.email.base import EmailSender
from app.modules.email.console import ConsoleEmailSender


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
GRADES = {"Стажёр", "Junior", "Middle", "Senior"}
VERIFY_TTL = timedelta(hours=24)
RESET_TTL = timedelta(minutes=30)
DELETE_CONFIRM = "УДАЛИТЬ"
logger = logging.getLogger(__name__)


class AuthService:
    def __init__(
        self,
        settings: Settings,
        http: httpx.AsyncClient,
        repository: AuthRepository,
        email_sender: EmailSender | None = None,
    ) -> None:
        self._settings = settings
        self._http = http
        self._repository = repository
        self._email_sender = email_sender or ConsoleEmailSender()
        self._google_jwks = JwksCache(GOOGLE_JWKS_URL, http)
        self._telegram_jwks = JwksCache(TELEGRAM_JWKS_URL, http)

    async def login_google(
        self,
        credential: str,
        request: Request,
    ) -> tuple[User, str]:
        payload = await verify_google_id_token(
            credential,
            self._settings.google_client_id,
            self._google_jwks,
        )
        data = {
            "username": None,
            "display_name": (
                payload.get("name")
                or payload.get("email")
                or "Google account"
            ),
            "avatar_url": payload.get("picture"),
            "email": payload.get("email"),
            "email_verified": bool(payload.get("email_verified")),
            "raw": payload,
        }
        user, _ = await self._repository.get_or_create_identity(
            "google",
            str(payload["sub"]),
            data,
        )
        token = await self._issue_session(user.id, request)
        return user, token

    async def login_telegram(
        self,
        code: str,
        state: str,
        state_cookie: str,
        request: Request,
    ) -> tuple[User, str]:
        expected_state, verifier = decode_state(
            self._settings.session_secret,
            state_cookie,
        )
        if not secrets.compare_digest(expected_state, state):
            raise AuthError("Invalid Telegram state")

        id_token = await exchange_code(
            self._http,
            self._settings.telegram_client_id,
            self._settings.telegram_client_secret,
            self._settings.telegram_redirect_uri,
            code,
            verifier,
        )
        payload = await verify_telegram_id_token(
            id_token,
            self._settings.telegram_client_id,
            self._telegram_jwks,
        )
        data = {
            "username": payload.get("preferred_username"),
            "display_name": (
                payload.get("name")
                or payload.get("preferred_username")
                or "Telegram account"
            ),
            "avatar_url": payload.get("picture"),
            "email": payload.get("email"),
            "raw": payload,
        }
        user, _ = await self._repository.get_or_create_identity(
            "telegram",
            str(payload["sub"]),
            data,
        )
        token = await self._issue_session(user.id, request)
        return user, token

    async def register_email(
        self,
        email: str,
        password: str,
        request: Request,
        *,
        accept_consent: bool,
        consent_version: str,
    ) -> tuple[User, str]:
        if not accept_consent or consent_version != self._settings.consent_version:
            raise AuthError(
                "Необходимо принять текущую версию согласия.",
                status_code=422,
                code="consent_required",
            )
        normalized = self._normalize_email(email)
        problem = password_problem(password)
        if problem:
            raise AuthError(problem, status_code=422, code="invalid_password")
        created = await self._repository.create_password_identity(
            normalized,
            hash_password(password),
        )
        if created is None:
            raise AuthError(
                "Аккаунт с таким email уже существует.",
                status_code=409,
                code="email_exists",
            )
        user, identity = created
        await self._repository.update_consent(
            user.id,
            consent_version,
            datetime.now(timezone.utc),
        )
        user.consent_version = consent_version
        await self._send_verification(user, identity.email or normalized)
        token = await self._issue_session(user.id, request)
        return user, token

    async def login_email(
        self,
        email: str,
        password: str,
        request: Request,
    ) -> tuple[User, str]:
        normalized = self._normalize_email(email)
        identity = await self._repository.get_identity("password", normalized)
        if identity is None or not verify_password(
            password, identity.password_hash
        ):
            raise AuthError(
                "Неверный email или пароль.",
                status_code=401,
                code="invalid_credentials",
            )
        user = await self._repository.get_user(identity.user_id)
        if user is None:
            raise AuthError("Пользователь не найден.", status_code=404)
        token = await self._issue_session(user.id, request)
        return user, token

    async def verify_email(self, token: str) -> bool:
        row = await self._repository.get_email_token(
            hash_email_token(token), "verify_email"
        )
        if row is None or row.used_at is not None:
            return False
        expires_at = row.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            return False
        await self._repository.mark_email_verified(row.user_id)
        await self._repository.use_email_token(row.id, datetime.now(timezone.utc))
        return True

    async def resend_verification(self, user: User) -> None:
        identities = await self._repository.list_identities(user.id)
        identity = next(
            (item for item in identities if item.provider == "password"),
            None,
        )
        if identity is None or not identity.email:
            raise AuthError(
                "У аккаунта нет email с паролем.",
                status_code=422,
                code="no_password_email",
            )
        if identity.email_verified_at is not None:
            raise AuthError(
                "Email уже подтверждён.",
                status_code=409,
                code="already_verified",
            )
        await self._send_verification(user, identity.email)

    async def forgot_password(self, email: str) -> None:
        try:
            normalized = self._normalize_email(email)
        except AuthError:
            return
        identity = await self._repository.get_identity("password", normalized)
        if identity is None or not identity.email:
            return
        user = await self._repository.get_user(identity.user_id)
        if user is None:
            return
        token = await self._issue_email_token(
            user.id, "reset_password", RESET_TTL
        )
        subject, text, html = reset_password_email(
            reset_url(self._settings, token)
        )
        await self._safe_send(identity.email, subject, text, html)

    async def reset_password(self, token: str, new_password: str) -> None:
        problem = password_problem(new_password)
        if problem:
            raise AuthError(problem, status_code=422, code="invalid_password")
        row = await self._repository.get_email_token(
            hash_email_token(token), "reset_password"
        )
        now = datetime.now(timezone.utc)
        if row is None or row.used_at is not None:
            raise AuthError(
                "Ссылка для сброса недействительна.",
                status_code=422,
                code="invalid_token",
            )
        expires_at = row.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= now:
            raise AuthError(
                "Срок действия ссылки истёк.",
                status_code=422,
                code="expired_token",
            )
        await self._repository.update_password_hash(
            row.user_id, hash_password(new_password)
        )
        await self._repository.mark_email_verified(row.user_id)
        await self._repository.use_email_token(row.id, now)
        await self._repository.revoke_all_sessions(row.user_id, now)

    async def change_password(
        self,
        user_id: UUID,
        current_password: str,
        new_password: str,
        current_token: str | None,
    ) -> None:
        identities = await self._repository.list_identities(user_id)
        identity = next(
            (item for item in identities if item.provider == "password"),
            None,
        )
        if identity is None or not verify_password(
            current_password, identity.password_hash
        ):
            raise AuthError(
                "Неверный текущий пароль.",
                status_code=401,
                code="invalid_credentials",
            )
        problem = password_problem(new_password)
        if problem:
            raise AuthError(problem, status_code=422, code="invalid_password")
        now = datetime.now(timezone.utc)
        await self._repository.update_password_hash(
            user_id, hash_password(new_password)
        )
        await self._repository.revoke_all_sessions(
            user_id,
            now,
            except_token_hash=self._hash_token(current_token) if current_token else None,
        )

    async def revoke_all_sessions(self, user_id: UUID) -> None:
        await self._repository.revoke_all_sessions(
            user_id, datetime.now(timezone.utc)
        )

    async def delete_account(
        self,
        user: User,
        confirm: str,
        password: str | None,
    ) -> None:
        if (user.profile or {}).get("demo"):
            raise AuthError(
                "Демо-аккаунт нельзя удалить.",
                status_code=403,
                code="demo_forbidden",
            )
        if confirm != DELETE_CONFIRM:
            raise AuthError(
                f"Введите {DELETE_CONFIRM} для подтверждения.",
                status_code=422,
                code="invalid_confirm",
            )
        identities = await self._repository.list_identities(user.id)
        identity = next(
            (item for item in identities if item.provider == "password"),
            None,
        )
        if identity is not None and not verify_password(
            password or "", identity.password_hash
        ):
            raise AuthError(
                "Неверный пароль.",
                status_code=401,
                code="invalid_credentials",
            )
        await self._repository.delete_account(user.id)

    async def accept_consent(
        self,
        user: User,
        version: str,
        accepted: bool,
    ) -> User:
        if not accepted or version != self._settings.consent_version:
            raise AuthError(
                "Необходимо принять текущую версию согласия.",
                status_code=422,
                code="consent_required",
            )
        updated = await self._repository.update_consent(
            user.id, version, datetime.now(timezone.utc)
        )
        if updated is None:
            raise AuthError("Пользователь не найден.", status_code=404)
        return updated

    async def _send_verification(self, user: User, email: str) -> None:
        token = await self._issue_email_token(
            user.id, "verify_email", VERIFY_TTL
        )
        subject, text, html = verification_email(
            verification_url(self._settings, token)
        )
        await self._safe_send(email, subject, text, html)

    async def _safe_send(
        self,
        to: str,
        subject: str,
        text: str,
        html: str | None,
    ) -> None:
        try:
            await self._email_sender.send(to, subject, text, html)
        except Exception:
            logger.exception("Email delivery failed")

    async def _issue_email_token(
        self,
        user_id: UUID,
        purpose: str,
        ttl: timedelta,
    ) -> str:
        token = new_email_token()
        now = datetime.now(timezone.utc)
        await self._repository.create_email_token(
            user_id,
            purpose,
            hash_email_token(token),
            now + ttl,
            now,
        )
        return token

    async def complete_onboarding(
        self,
        user_id: UUID,
        *,
        nickname: str,
        direction: str,
        grade: str,
    ) -> User:
        nickname = nickname.strip()
        direction = direction.strip()
        grade = grade.strip()
        if len(nickname) < 2:
            raise AuthError(
                "Ник должен содержать не меньше 2 символов.",
                status_code=422,
                code="invalid_nickname",
            )
        if not direction:
            raise AuthError(
                "Укажите направление.",
                status_code=422,
                code="invalid_direction",
            )
        if grade not in GRADES:
            raise AuthError(
                "Выберите грейд.",
                status_code=422,
                code="invalid_grade",
            )
        user = await self._repository.get_user(user_id)
        if user is None:
            raise AuthError("Пользователь не найден.", status_code=404)
        profile = {
            **(user.profile or {}),
            "direction": direction[:64],
            "grade": grade,
            "onboarded": True,
        }
        updated = await self._repository.update_profile(
            user_id,
            display_name=nickname[:40],
            profile=profile,
        )
        if updated is None:
            raise AuthError("Пользователь не найден.", status_code=404)
        return updated

    @staticmethod
    def _normalize_email(email: str) -> str:
        normalized = email.strip().lower()
        if not EMAIL_RE.match(normalized):
            raise AuthError(
                "Проверьте email.",
                status_code=422,
                code="invalid_email",
            )
        return normalized

    async def telegram_start(self) -> tuple[str, str]:
        state = secrets.token_urlsafe(24)
        verifier, challenge = pkce_pair()
        url = build_auth_url(
            self._settings.telegram_client_id,
            self._settings.telegram_redirect_uri,
            state,
            challenge,
        )
        state_cookie = encode_state(
            self._settings.session_secret,
            state,
            verifier,
        )
        return url, state_cookie

    async def current_user(self, token: str | None) -> User | None:
        if not token:
            return None
        token_hash = self._hash_token(token)
        row = await self._repository.get_session(token_hash)
        if row is None or row.revoked_at is not None:
            return None
        expires_at = row.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            return None
        return await self._repository.get_user(row.user_id)

    async def logout(self, token: str | None) -> None:
        if token:
            await self._repository.revoke_session(
                self._hash_token(token),
                datetime.now(timezone.utc),
            )

    async def user_payload(self, user: User) -> UserOut:
        identities = await self._repository.list_identities(user.id)
        password_identity = next(
            (item for item in identities if item.provider == "password"),
            None,
        )
        email_identity = password_identity or next(
            (item for item in identities if item.email),
            None,
        )
        email = email_identity.email if email_identity else None
        email_verified = bool(
            email_identity and email_identity.email_verified_at is not None
        )
        is_demo = bool((user.profile or {}).get("demo"))
        consent_accepted = is_demo or (
            user.consent_version is not None
            and user.consent_version == self._settings.consent_version
        )
        return UserOut(
            id=user.id,
            display_name=user.display_name or "",
            avatar_url=user.avatar_url,
            profile=user.profile or {},
            identities=[
                IdentityOut(
                    provider=item.provider,
                    username=item.username,
                    display_name=item.display_name,
                    avatar_url=item.avatar_url,
                    email=item.email,
                )
                for item in identities
            ],
            email=email,
            email_verified=email_verified,
            has_password=password_identity is not None,
            consent_version=user.consent_version,
            consent_required_version=self._settings.consent_version,
            consent_accepted=consent_accepted,
        )

    async def update_profile(
        self,
        user_id: UUID,
        *,
        display_name: str | None,
        avatar_url: str | None,
        profile: dict[str, Any] | None,
    ) -> UserOut | None:
        if profile is not None:
            if len(json.dumps(profile, ensure_ascii=False)) > 10_240:
                raise AuthError(
                    "Профиль слишком большой.",
                    status_code=422,
                    code="profile_too_large",
                )
            direction = profile.get("direction")
            if direction is not None:
                if not isinstance(direction, str) or not 2 <= len(direction.strip()) <= 64:
                    raise AuthError(
                        "Некорректное направление.",
                        status_code=422,
                        code="invalid_direction",
                    )
            grade = profile.get("grade")
            if grade is not None and grade not in GRADES:
                raise AuthError(
                    "Некорректный грейд.",
                    status_code=422,
                    code="invalid_grade",
                )
        user = await self._repository.update_profile(
            user_id,
            display_name=display_name,
            avatar_url=avatar_url,
            profile=profile,
        )
        if user is None:
            return None
        return await self.user_payload(user)

    def set_session_cookie(self, response: Response, token: str) -> None:
        response.set_cookie(
            key=self._settings.session_cookie_name,
            value=token,
            max_age=self._settings.session_ttl_days * 86_400,
            httponly=True,
            secure=self._settings.cookie_secure,
            samesite=self._settings.cookie_samesite,
            path="/",
        )

    def clear_session_cookie(self, response: Response) -> None:
        response.delete_cookie(self._settings.session_cookie_name, path="/")

    def set_state_cookie(self, response: Response, value: str) -> None:
        response.set_cookie(
            key=TELEGRAM_STATE_COOKIE,
            value=value,
            max_age=600,
            httponly=True,
            secure=self._settings.cookie_secure,
            samesite="lax",
            path="/",
        )

    def clear_state_cookie(self, response: Response) -> None:
        response.delete_cookie(TELEGRAM_STATE_COOKIE, path="/")

    async def _issue_session(self, user_id: UUID, request: Request) -> str:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=self._settings.session_ttl_days
        )
        await self._repository.create_session(
            user_id,
            self._hash_token(token),
            expires_at,
            request.headers.get("user-agent", "")[:255] or None,
            request.client.host if request.client else None,
        )
        return token

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

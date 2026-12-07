import hashlib
import secrets

from app.core.config import Settings


def new_email_token() -> str:
    return secrets.token_urlsafe(32)


def hash_email_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verification_url(settings: Settings, token: str) -> str:
    return (
        f"{settings.app_public_url.rstrip('/')}/api/v1/auth/email/verify"
        f"?token={token}"
    )


def reset_url(settings: Settings, token: str) -> str:
    return f"{settings.app_public_url.rstrip('/')}/reset-password?token={token}"

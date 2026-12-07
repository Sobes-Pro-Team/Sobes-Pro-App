from uuid import UUID

from fastapi import Depends, HTTPException, Request

from app.core.config import settings
from app.core.db.connection import database
from app.core.db.models import User
from app.modules.auth.demo import DEMO_USER_ID, ensure_demo_user
from app.modules.auth.repository import AuthRepository
from app.modules.auth.service import AuthService
from app.modules.email.factory import get_email_sender


def get_auth_repository() -> AuthRepository:
    return AuthRepository(database)


def get_auth_service(
    request: Request,
    repository: AuthRepository = Depends(get_auth_repository),
) -> AuthService:
    return AuthService(
        settings,
        getattr(request.app.state, "http", None),
        repository,
        get_email_sender(settings),
    )


async def get_optional_user(
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> User | None:
    token = request.cookies.get(settings.session_cookie_name)
    user = await service.current_user(token)
    if user is not None:
        return user
    if settings.demo_mode:
        return await ensure_demo_user(database)
    return None


async def get_current_user(
    user: User | None = Depends(get_optional_user),
) -> User:
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


async def get_current_user_id(
    user: User | None = Depends(get_optional_user),
) -> UUID:
    if user is not None:
        return user.id
    if settings.demo_mode:
        return DEMO_USER_ID
    raise HTTPException(status_code=401, detail="Not authenticated")

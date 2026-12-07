import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse

from app.api.v1.deps import (
    auth_forgot_rate_limit,
    auth_ip_rate_limit,
    auth_resend_rate_limit,
)
from app.core.config import settings
from app.core.db.models import User
from app.modules.auth.deps import get_auth_service, get_current_user
from app.modules.auth.errors import AuthError
from app.modules.auth.providers.telegram import TELEGRAM_STATE_COOKIE
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    ConsentRequest,
    DeleteAccountRequest,
    EmailAuthRequest,
    EmailRegisterRequest,
    ForgotPasswordRequest,
    GoogleLoginRequest,
    OnboardingRequest,
    ResetPasswordRequest,
    UserOut,
)
from app.modules.auth.service import AuthService


router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/google", response_model=UserOut)
async def login_google(
    payload: GoogleLoginRequest,
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
) -> UserOut:
    user, token = await service.login_google(payload.credential, request)
    service.set_session_cookie(response, token)
    return await service.user_payload(user)


@router.post("/register", response_model=UserOut)
async def register(
    payload: EmailRegisterRequest,
    request: Request,
    response: Response,
    _rate: None = Depends(auth_ip_rate_limit),
    service: AuthService = Depends(get_auth_service),
) -> UserOut:
    user, token = await service.register_email(
        payload.email,
        payload.password,
        request,
        accept_consent=payload.accept_consent,
        consent_version=payload.consent_version,
    )
    service.set_session_cookie(response, token)
    return await service.user_payload(user)


@router.post("/login", response_model=UserOut)
async def login(
    payload: EmailAuthRequest,
    request: Request,
    response: Response,
    _rate: None = Depends(auth_ip_rate_limit),
    service: AuthService = Depends(get_auth_service),
) -> UserOut:
    user, token = await service.login_email(
        payload.email, payload.password, request
    )
    service.set_session_cookie(response, token)
    return await service.user_payload(user)


@router.get("/email/verify")
async def verify_email(
    token: str = Query(...),
    service: AuthService = Depends(get_auth_service),
) -> RedirectResponse:
    verified = await service.verify_email(token)
    suffix = "1" if verified else "0"
    return RedirectResponse(
        f"{settings.app_public_url.rstrip('/')}/?email_verified={suffix}"
    )


@router.post("/email/resend", status_code=204)
async def resend_verification(
    user: User = Depends(get_current_user),
    _rate: None = Depends(auth_resend_rate_limit),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    await service.resend_verification(user)
    return Response(status_code=204)


@router.post("/password/forgot", status_code=204)
async def forgot_password(
    payload: ForgotPasswordRequest,
    _rate: None = Depends(auth_forgot_rate_limit),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    await service.forgot_password(payload.email)
    return Response(status_code=204)


@router.post("/password/reset", status_code=204)
async def reset_password(
    payload: ResetPasswordRequest,
    response: Response,
    service: AuthService = Depends(get_auth_service),
) -> Response:
    await service.reset_password(payload.token, payload.new_password)
    service.clear_session_cookie(response)
    response.status_code = 204
    return response


@router.post("/password/change", status_code=204)
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    await service.change_password(
        user.id,
        payload.current_password,
        payload.new_password,
        request.cookies.get(settings.session_cookie_name),
    )
    return Response(status_code=204)


@router.post("/sessions/revoke-all", status_code=204)
async def revoke_all_sessions(
    response: Response,
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    await service.revoke_all_sessions(user.id)
    service.clear_session_cookie(response)
    response.status_code = 204
    return response


@router.delete("/account", status_code=204)
async def delete_account(
    payload: DeleteAccountRequest,
    response: Response,
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    await service.delete_account(user, payload.confirm, payload.password)
    service.clear_session_cookie(response)
    response.status_code = 204
    return response


@router.post("/consent", response_model=UserOut)
async def accept_consent(
    payload: ConsentRequest,
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> UserOut:
    updated = await service.accept_consent(
        user, payload.version, payload.accepted
    )
    return await service.user_payload(updated)


@router.post("/onboarding", response_model=UserOut)
async def onboarding(
    payload: OnboardingRequest,
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> UserOut:
    updated = await service.complete_onboarding(
        user.id,
        nickname=payload.nickname,
        direction=payload.direction,
        grade=payload.grade,
    )
    return await service.user_payload(updated)


@router.get("/telegram/start")
async def telegram_start(
    service: AuthService = Depends(get_auth_service),
) -> RedirectResponse:
    url, state_cookie = await service.telegram_start()
    response = RedirectResponse(url)
    service.set_state_cookie(response, state_cookie)
    return response


@router.get("/telegram/callback")
async def telegram_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(...),
    service: AuthService = Depends(get_auth_service),
) -> RedirectResponse:
    state_cookie = request.cookies.get(TELEGRAM_STATE_COOKIE)
    if not state_cookie:
        logger.warning("Telegram callback without state cookie")
        return _login_redirect("telegram_state_missing")
    try:
        user, token = await service.login_telegram(
            code,
            state,
            state_cookie,
            request,
        )
    except AuthError as exc:
        logger.warning("Telegram login failed: %s", exc)
        return _login_redirect("telegram_failed")

    response = RedirectResponse(settings.app_public_url)
    service.set_session_cookie(response, token)
    service.clear_state_cookie(response)
    return response


@router.post("/logout", status_code=204)
async def logout(
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
) -> Response:
    token = request.cookies.get(settings.session_cookie_name)
    await service.logout(token)
    service.clear_session_cookie(response)
    response.status_code = 204
    return response


@router.get("/me", response_model=UserOut)
async def me(
    user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> UserOut:
    return await service.user_payload(user)


def _login_redirect(reason: str) -> RedirectResponse:
    url = f"{settings.app_public_url}?auth_error={quote(reason)}"
    return RedirectResponse(url)

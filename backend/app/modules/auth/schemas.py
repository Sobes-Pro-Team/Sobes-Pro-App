from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=10)


class EmailAuthRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=200)


class EmailRegisterRequest(EmailAuthRequest):
    accept_consent: bool
    consent_version: str = Field(min_length=1, max_length=32)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=500)
    new_password: str = Field(min_length=1, max_length=200)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=1, max_length=200)


class DeleteAccountRequest(BaseModel):
    confirm: str = Field(min_length=1, max_length=32)
    password: str | None = Field(default=None, max_length=200)


class ConsentRequest(BaseModel):
    version: str = Field(min_length=1, max_length=32)
    accepted: bool


class OnboardingRequest(BaseModel):
    nickname: str = Field(min_length=2, max_length=40)
    direction: str = Field(min_length=2, max_length=64)
    grade: str = Field(min_length=2, max_length=32)


class IdentityOut(BaseModel):
    provider: str
    username: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None
    email: str | None = None


class UserOut(BaseModel):
    id: UUID
    display_name: str
    avatar_url: str | None = None
    profile: dict[str, Any] = Field(default_factory=dict)
    identities: list[IdentityOut] = Field(default_factory=list)
    email: str | None = None
    email_verified: bool = False
    has_password: bool = False
    consent_version: str | None = None
    consent_required_version: str = ""
    consent_accepted: bool = False


class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)
    avatar_url: str | None = None
    profile: dict[str, Any] | None = None

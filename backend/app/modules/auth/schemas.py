from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=10)


class EmailAuthRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=200)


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


class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)
    avatar_url: str | None = None
    profile: dict[str, Any] | None = None

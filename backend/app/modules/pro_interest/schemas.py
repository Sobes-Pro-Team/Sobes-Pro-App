from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ProInterestClickIn(BaseModel):
    source: str = Field(default="profile_card", max_length=32)


class ProInterestSummaryOut(BaseModel):
    users: int
    clicks: int
    clicked: bool
    my_clicks: int


class ProInterestAdminRow(BaseModel):
    user_id: UUID
    display_name: str
    email: str | None = None
    direction: str | None = None
    grade: str | None = None
    clicks: int
    first_clicked_at: datetime
    last_clicked_at: datetime
    last_source: str

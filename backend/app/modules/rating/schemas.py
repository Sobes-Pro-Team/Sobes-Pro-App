from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.modules.tests.rating_schemas import LeagueOut


class LeagueWeekOut(BaseModel):
    start: date
    end: datetime


class LeagueGroupOut(BaseModel):
    size: int
    promotion_zone: int
    demotion_zone: int
    promotion_threshold: int


class LeagueEntryOut(BaseModel):
    rank: int
    user_id: UUID
    display_name: str
    initial: str
    avatar_url: str | None = None
    points: int
    is_me: bool = False


class LeagueMeOut(BaseModel):
    rank: int
    points: int
    gap_to_promotion: int
    in_promotion: bool
    in_demotion: bool


class WeekIntroOut(BaseModel):
    type: Literal["promoted", "demoted"]
    league: LeagueOut
    from_league: LeagueOut | None = None
    points: int
    rank: int
    streak_days: int


class LeagueOverviewOut(BaseModel):
    week: LeagueWeekOut
    league: LeagueOut
    group: LeagueGroupOut
    me: LeagueMeOut | None
    entries: list[LeagueEntryOut]
    intro: WeekIntroOut | None = None
    opt_out: bool = False


class LeagueOptOutIn(BaseModel):
    opt_out: bool

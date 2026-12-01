from datetime import datetime

from pydantic import BaseModel


class LeagueOut(BaseModel):
    code: str
    title: str
    short: str


class RatingProfileOut(BaseModel):
    total_points: int
    weekly_points: int
    tests_completed: int
    correct_answers: int
    best_accuracy: int
    streak_days: int
    streak_multiplier: float
    league: LeagueOut
    league_rank: int
    rank_delta: int | None
    tests_today: int
    daily_goal: int
    week_end: datetime
    opt_out: bool = False

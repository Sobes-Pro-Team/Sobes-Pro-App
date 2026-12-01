from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.modules.tests.rating_schemas import LeagueOut


class TestLanguageOut(BaseModel):
    slug: str
    title: str
    icon: str
    tests_count: int
    best_correct: int
    best_total: int
    attempts_count: int


class TestStatsOut(BaseModel):
    completed_count: int


class TestQuestionOut(BaseModel):
    id: UUID
    question: str
    options: list[str]


class TestAttemptCreate(BaseModel):
    language: str


class TestAttemptOut(BaseModel):
    attempt_id: UUID
    language: str
    language_title: str
    total: int
    questions: list[TestQuestionOut]


class TestAnswerCreate(BaseModel):
    question_id: UUID
    selected_index: int


class TestAnswerOut(BaseModel):
    question_id: UUID
    selected_index: int
    correct_index: int
    correct_option: str
    is_correct: bool
    points: int
    attempt_points: int
    correct_streak: int
    answered_count: int
    correct_count: int
    finished: bool


class TestWrongQuestion(BaseModel):
    question: str
    options: list[str]
    selected_index: int
    correct_index: int
    correct_option: str


class TestPointsBreakdown(BaseModel):
    correct: int
    completion: int
    first_of_day: int
    difficulty: float = 1.0
    repeat: float = 1.0
    daily_cap: float = 1.0
    multiplier: float


class TestResultOut(BaseModel):
    attempt_id: UUID
    language: str
    language_title: str
    correct_count: int
    total: int
    points_earned: int
    points_breakdown: TestPointsBreakdown
    total_points: int
    weekly_points: int = 0
    streak_days: int
    league: LeagueOut
    league_rank: int
    rank_delta: int | None
    wrong_questions: list[TestWrongQuestion]


class TestAttemptSummary(BaseModel):
    id: UUID
    language: str
    language_title: str
    correct_count: int
    total: int
    lives: int
    status: Literal["in_progress", "finished"]
    created_at: datetime
    finished_at: datetime | None

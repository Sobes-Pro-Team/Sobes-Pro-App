from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


BASE_POINTS_PER_CORRECT = 2
COMPLETION_BONUS = 10
FIRST_TEST_OF_DAY_BONUS = 5
DAILY_GOAL = 10
DAILY_CAP = 120
GROUP_SIZE = 20
PROMOTION_ZONE = 5
DEMOTION_ZONE = 3
PROMOTION_MIN_POINTS = 50


@dataclass(frozen=True)
class League:
    code: str
    title: str
    short: str


LEAGUE_ORDER = ("bronze", "silver", "gold", "emerald", "diamond")

LEAGUES: tuple[tuple[int, League], ...] = (
    (0, League("bronze", "Бронзовая лига", "Бронза")),
    (100, League("silver", "Серебряная лига", "Серебр.")),
    (500, League("gold", "Золотая лига", "Золото")),
    (1500, League("emerald", "Изумрудная лига", "Изумруд")),
    (3000, League("diamond", "Алмазная лига", "Алмаз")),
)

LEAGUE_BY_CODE = {league.code: league for _, league in LEAGUES}


def league_by_code(code: str) -> League:
    return LEAGUE_BY_CODE.get(code, LEAGUES[0][1])


def next_league(code: str) -> League | None:
    try:
        index = LEAGUE_ORDER.index(code)
    except ValueError:
        index = 0
    if index + 1 >= len(LEAGUE_ORDER):
        return None
    return league_by_code(LEAGUE_ORDER[index + 1])


def previous_league(code: str) -> League | None:
    try:
        index = LEAGUE_ORDER.index(code)
    except ValueError:
        index = 0
    if index <= 0:
        return None
    return league_by_code(LEAGUE_ORDER[index - 1])


def league_for_points(points: int) -> League:
    current = LEAGUES[0][1]
    for threshold, league in LEAGUES:
        if points >= threshold:
            current = league
    return current


def league_bounds(points: int) -> tuple[int, int | None]:
    index = 0
    for position, (threshold, _) in enumerate(LEAGUES):
        if points >= threshold:
            index = position
    lower = LEAGUES[index][0]
    upper = LEAGUES[index + 1][0] if index + 1 < len(LEAGUES) else None
    return lower, upper


def streak_multiplier_bp(streak_days: int) -> int:
    """Multiplier in basis points: 110 == x1.1."""
    if streak_days >= 14:
        return 130
    if streak_days >= 7:
        return 120
    if streak_days >= 3:
        return 110
    return 100


def difficulty_bp(difficulty: str) -> int:
    return {"easy": 100, "medium": 120, "hard": 150}.get(difficulty, 100)


def repeat_multiplier_bp(repeat_index: int) -> int:
    """0 - first pass, 1 - first replay, 2+ - further replays."""
    if repeat_index <= 0:
        return 100
    if repeat_index == 1:
        return 50
    return 0


def _round(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class ScoreBreakdown:
    correct_points: int
    completion_bonus: int
    daily_bonus: int
    difficulty_bp: int
    repeat_bp: int
    streak_bp: int
    daily_cap_bp: int
    points: int

    @property
    def base_points(self) -> int:
        return self.correct_points + self.completion_bonus + self.daily_bonus

    @property
    def difficulty(self) -> float:
        return self.difficulty_bp / 100

    @property
    def repeat_multiplier(self) -> float:
        return self.repeat_bp / 100

    @property
    def multiplier(self) -> float:
        return self.streak_bp / 100

    @property
    def daily_cap(self) -> float:
        return self.daily_cap_bp / 100


def calculate(
    *,
    correct_count: int,
    total_count: int,
    answered_count: int,
    first_test_of_day: bool,
    streak_days: int,
    difficulty: str = "easy",
    repeat_index: int = 0,
    daily_points_before: int = 0,
) -> ScoreBreakdown:
    if answered_count <= 0:
        return ScoreBreakdown(0, 0, 0, 100, 100, 100, 100, 0)

    completed = total_count > 0 and answered_count >= total_count
    correct_points = BASE_POINTS_PER_CORRECT * correct_count
    completion_bonus = COMPLETION_BONUS if completed else 0
    daily_bonus = FIRST_TEST_OF_DAY_BONUS if first_test_of_day else 0
    diff_bp = difficulty_bp(difficulty)
    repeat_bp = repeat_multiplier_bp(repeat_index)
    streak_bp = streak_multiplier_bp(streak_days)

    base = correct_points + completion_bonus + daily_bonus
    raw = (
        Decimal(base * diff_bp * repeat_bp * streak_bp)
        / Decimal(1_000_000)
    )
    remaining = max(0, DAILY_CAP - daily_points_before)
    if raw <= remaining:
        points = _round(raw)
        cap_bp = 100
    else:
        capped = Decimal(remaining) + (raw - remaining) * Decimal("0.5")
        points = _round(capped)
        cap_bp = 50

    return ScoreBreakdown(
        correct_points=correct_points,
        completion_bonus=completion_bonus,
        daily_bonus=daily_bonus,
        difficulty_bp=diff_bp,
        repeat_bp=repeat_bp,
        streak_bp=streak_bp,
        daily_cap_bp=cap_bp,
        points=points,
    )

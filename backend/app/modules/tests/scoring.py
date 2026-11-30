from dataclasses import dataclass


BASE_POINTS_PER_CORRECT = 2
COMPLETION_BONUS = 10
FIRST_TEST_OF_DAY_BONUS = 5
DAILY_GOAL = 10


@dataclass(frozen=True)
class League:
    code: str
    title: str
    short: str


LEAGUES: tuple[tuple[int, League], ...] = (
    (0, League("bronze", "Бронзовая лига", "Бронза")),
    (100, League("silver", "Серебряная лига", "Серебр.")),
    (500, League("gold", "Золотая лига", "Золото")),
    (1500, League("platinum", "Платиновая лига", "Платина")),
)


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
    if streak_days >= 30:
        return 125
    if streak_days >= 14:
        return 120
    if streak_days >= 7:
        return 115
    if streak_days >= 3:
        return 110
    return 100


@dataclass(frozen=True)
class ScoreBreakdown:
    correct_points: int
    completion_bonus: int
    daily_bonus: int
    multiplier_bp: int

    @property
    def base_points(self) -> int:
        return self.correct_points + self.completion_bonus + self.daily_bonus

    @property
    def points(self) -> int:
        return (self.base_points * self.multiplier_bp + 50) // 100

    @property
    def multiplier(self) -> float:
        return self.multiplier_bp / 100


def calculate(
    *,
    correct_count: int,
    total_count: int,
    answered_count: int,
    first_test_of_day: bool,
    streak_days: int,
) -> ScoreBreakdown:
    if answered_count <= 0:
        return ScoreBreakdown(0, 0, 0, 100)

    completed = total_count > 0 and answered_count >= total_count
    return ScoreBreakdown(
        correct_points=BASE_POINTS_PER_CORRECT * correct_count,
        completion_bonus=COMPLETION_BONUS if completed else 0,
        daily_bonus=FIRST_TEST_OF_DAY_BONUS if first_test_of_day else 0,
        multiplier_bp=streak_multiplier_bp(streak_days),
    )

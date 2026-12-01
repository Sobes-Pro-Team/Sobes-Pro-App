from app.modules.tests import scoring


def test_designed_example_is_34_points() -> None:
    breakdown = scoring.calculate(
        correct_count=8,
        total_count=10,
        answered_count=10,
        first_test_of_day=True,
        streak_days=3,
    )

    assert breakdown.correct_points == 16
    assert breakdown.completion_bonus == 10
    assert breakdown.daily_bonus == 5
    assert breakdown.streak_bp == 110
    assert breakdown.points == 34


def test_completion_and_daily_bonuses_are_conditional() -> None:
    partial = scoring.calculate(
        correct_count=3,
        total_count=10,
        answered_count=3,
        first_test_of_day=True,
        streak_days=1,
    )
    repeated = scoring.calculate(
        correct_count=10,
        total_count=10,
        answered_count=10,
        first_test_of_day=False,
        streak_days=1,
    )

    assert partial.completion_bonus == 0
    assert partial.points == 11
    assert repeated.daily_bonus == 0
    assert repeated.points == 30


def test_empty_attempt_yields_no_points() -> None:
    breakdown = scoring.calculate(
        correct_count=0,
        total_count=10,
        answered_count=0,
        first_test_of_day=True,
        streak_days=10,
    )

    assert breakdown.points == 0


def test_streak_multiplier_steps() -> None:
    assert scoring.streak_multiplier_bp(1) == 100
    assert scoring.streak_multiplier_bp(3) == 110
    assert scoring.streak_multiplier_bp(7) == 120
    assert scoring.streak_multiplier_bp(14) == 130
    assert scoring.streak_multiplier_bp(30) == 130


def test_difficulty_and_repeat_multipliers() -> None:
    hard = scoring.calculate(
        correct_count=10,
        total_count=10,
        answered_count=10,
        first_test_of_day=True,
        streak_days=1,
        difficulty="hard",
    )
    replay = scoring.calculate(
        correct_count=10,
        total_count=10,
        answered_count=10,
        first_test_of_day=False,
        streak_days=1,
        repeat_index=1,
    )
    third = scoring.calculate(
        correct_count=10,
        total_count=10,
        answered_count=10,
        first_test_of_day=False,
        streak_days=1,
        repeat_index=2,
    )

    assert hard.difficulty_bp == 150
    assert hard.points == 53
    assert replay.repeat_bp == 50
    assert replay.points == 15
    assert third.points == 0


def test_daily_cap_halves_overflow() -> None:
    breakdown = scoring.calculate(
        correct_count=10,
        total_count=10,
        answered_count=10,
        first_test_of_day=True,
        streak_days=1,
        daily_points_before=100,
    )

    assert breakdown.daily_cap_bp == 50
    assert breakdown.points == 28


def test_league_thresholds() -> None:
    assert scoring.league_for_points(0).code == "bronze"
    assert scoring.league_for_points(99).code == "bronze"
    assert scoring.league_for_points(100).code == "silver"
    assert scoring.league_for_points(499).code == "silver"
    assert scoring.league_for_points(500).code == "gold"
    assert scoring.league_for_points(1500).code == "emerald"
    assert scoring.league_for_points(3000).code == "diamond"
    assert scoring.league_bounds(124) == (100, 500)
    assert scoring.league_bounds(2000) == (1500, 3000)

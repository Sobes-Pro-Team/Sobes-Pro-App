from datetime import datetime, timezone

from app.modules.rating.weeks import MINSK, week_start_for


def test_week_starts_on_monday_in_minsk() -> None:
    monday = datetime(2026, 11, 30, 0, 0, tzinfo=MINSK)
    sunday = datetime(2026, 12, 6, 23, 59, tzinfo=MINSK)
    next_monday = datetime(2026, 12, 7, 0, 0, tzinfo=MINSK)

    assert week_start_for(monday).isoformat() == "2026-11-30"
    assert week_start_for(sunday).isoformat() == "2026-11-30"
    assert week_start_for(next_monday).isoformat() == "2026-12-07"


def test_week_start_converts_utc_to_minsk() -> None:
    # 22:30 UTC Sunday is already Monday 01:30 in Minsk.
    moment = datetime(2026, 12, 6, 22, 30, tzinfo=timezone.utc)
    assert week_start_for(moment).isoformat() == "2026-12-07"

from datetime import date, datetime, time, timedelta, timezone

try:
    from zoneinfo import ZoneInfo

    MINSK = ZoneInfo("Europe/Minsk")
except Exception:  # pragma: no cover - fallback for minimal images
    MINSK = timezone(timedelta(hours=3))


def as_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def week_start_for(moment: datetime) -> date:
    local = as_utc(moment).astimezone(MINSK)
    return local.date() - timedelta(days=local.weekday())


def current_week_start(now: datetime | None = None) -> date:
    return week_start_for(now or datetime.now(timezone.utc))


def previous_week_start(week_start: date) -> date:
    return week_start - timedelta(days=7)


def week_bounds(week_start: date) -> tuple[datetime, datetime]:
    start = datetime.combine(week_start, time.min, tzinfo=MINSK)
    end = datetime.combine(week_start + timedelta(days=7), time.min, tzinfo=MINSK)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def week_end(week_start: date) -> datetime:
    return datetime.combine(
        week_start + timedelta(days=7), time.min, tzinfo=MINSK
    )


def day_bounds(moment: datetime) -> tuple[datetime, datetime]:
    local = as_utc(moment).astimezone(MINSK)
    start = datetime.combine(local.date(), time.min, tzinfo=MINSK)
    return start.astimezone(timezone.utc), (
        start + timedelta(days=1)
    ).astimezone(timezone.utc)

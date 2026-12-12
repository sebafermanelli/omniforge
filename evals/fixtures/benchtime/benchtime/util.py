"""Small helpers shared by the handlers: time parsing and display formatting."""
from datetime import datetime, timedelta, timezone

TIME_FORMAT = "%Y-%m-%dT%H:%M"


def now():
    """Current UTC time, naive, truncated to the minute."""
    return datetime.now(timezone.utc).replace(tzinfo=None, second=0, microsecond=0)


def parse_time(text):
    return datetime.strptime(text, TIME_FORMAT)


def format_time(moment):
    return moment.strftime(TIME_FORMAT)


def now_text():
    return format_time(now())


def later(minutes=0, hours=0):
    return format_time(now() + timedelta(minutes=minutes, hours=hours))


def hours_between(starts_at, ends_at):
    delta = parse_time(ends_at) - parse_time(starts_at)
    return delta.total_seconds() / 3600


def month_bounds(month):
    """'2026-03' -> ('2026-03-01T00:00', '2026-04-01T00:00')."""
    first = datetime.strptime(month, "%Y-%m")
    following = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    return format_time(first), format_time(following)


def format_money(amount):
    """Amount as shown to people: always two decimals."""
    return f"{amount:.2f}"


def clean_text(value, limit=200):
    """Collapse whitespace and cap the length of a free-text field."""
    return " ".join(str(value or "").split())[:limit]


def as_int(value):
    """The value as an int when it is one (or a digit string), else None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None

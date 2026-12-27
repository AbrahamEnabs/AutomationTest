from datetime import (
    date,
    datetime,
    time,
    timedelta,
    timezone,
)
from typing import Optional, Union
from zoneinfo import ZoneInfo

from dateutil import parser


DateInput = Union[str, date, datetime]


# ==========================================================
# TIMEZONE CONFIGURATION
# ==========================================================

DEFAULT_TIMEZONE = "Africa/Lagos"


# ==========================================================
# DATE PARSING
# ==========================================================

def parse_date(
    value: DateInput,
    dayfirst: bool = False,
) -> date:
    """
    Converts supported date inputs into a Python date.
    """

    if value is None:
        raise ValueError("Date value cannot be None.")

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):

        value = value.strip()

        if not value:
            raise ValueError("Date string cannot be empty.")

        try:
            return parser.parse(
                value,
                dayfirst=dayfirst,
            ).date()

        except (ValueError, OverflowError) as exc:
            raise ValueError(
                f"Invalid date value: {value}"
            ) from exc

    raise TypeError(
        f"Unsupported date type: {type(value).__name__}"
    )


def parse_datetime(
    value: Union[str, date, datetime],
    default_timezone: str = DEFAULT_TIMEZONE,
) -> datetime:
    """
    Converts supported inputs into timezone-aware datetime.
    """

    tz = ZoneInfo(default_timezone)

    if isinstance(value, datetime):

        if value.tzinfo is None:
            return value.replace(tzinfo=tz)

        return value

    if isinstance(value, date):

        return datetime.combine(
            value,
            time.min,
            tzinfo=tz,
        )

    if isinstance(value, str):

        value = value.strip()

        if not value:
            raise ValueError("Datetime string cannot be empty.")

        try:

            parsed = parser.parse(value)

            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=tz)

            return parsed

        except (ValueError, OverflowError) as exc:

            raise ValueError(
                f"Invalid datetime value: {value}"
            ) from exc

    raise TypeError(
        f"Unsupported datetime type: {type(value).__name__}"
    )


# ==========================================================
# DATE NORMALIZATION
# ==========================================================

def normalize_date(
    value: DateInput,
    dayfirst: bool = False,
) -> str:
    """
    Returns date in ISO format: YYYY-MM-DD.
    """

    return parse_date(
        value,
        dayfirst=dayfirst,
    ).isoformat()


def normalize_datetime(
    value: Union[str, date, datetime],
    target_timezone: str = DEFAULT_TIMEZONE,
) -> str:
    """
    Converts datetime to a normalized ISO 8601 string.
    """

    parsed = parse_datetime(value)

    return parsed.astimezone(
        ZoneInfo(target_timezone)
    ).isoformat()


# ==========================================================
# DATE COMPARISON
# ==========================================================

def dates_equal(
    date_a: DateInput,
    date_b: DateInput,
) -> bool:

    return parse_date(date_a) == parse_date(date_b)


def datetime_difference(
    datetime_a: Union[str, datetime],
    datetime_b: Union[str, datetime],
) -> timedelta:

    first = parse_datetime(datetime_a)
    second = parse_datetime(datetime_b)

    return abs(first - second)


def days_between(
    date_a: DateInput,
    date_b: DateInput,
) -> int:

    first = parse_date(date_a)
    second = parse_date(date_b)

    return abs((first - second).days)


def is_within_date_tolerance(
    date_a: DateInput,
    date_b: DateInput,
    tolerance_days: int = 0,
) -> bool:

    if tolerance_days < 0:
        raise ValueError(
            "Tolerance cannot be negative."
        )

    return days_between(
        date_a,
        date_b,
    ) <= tolerance_days


# ==========================================================
# DATE RANGE OPERATIONS
# ==========================================================

def get_date_range(
    start_date: DateInput,
    end_date: DateInput,
) -> tuple[date, date]:

    start = parse_date(start_date)
    end = parse_date(end_date)

    if start > end:
        raise ValueError(
            "Start date cannot be after end date."
        )

    return start, end


def is_date_in_range(
    value: DateInput,
    start_date: DateInput,
    end_date: DateInput,
) -> bool:

    current = parse_date(value)

    start, end = get_date_range(
        start_date,
        end_date,
    )

    return start <= current <= end


# ==========================================================
# DATE WINDOW OPERATIONS
# ==========================================================

def add_business_days(
    value: DateInput,
    business_days: int,
) -> date:
    """
    Adds business days, excluding Saturday and Sunday.

    Public holidays are not excluded.
    """

    if business_days < 0:
        raise ValueError(
            "Business days cannot be negative."
        )

    current = parse_date(value)
    added = 0

    while added < business_days:

        current += timedelta(days=1)

        if current.weekday() < 5:
            added += 1

    return current


def start_of_day(
    value: DateInput,
) -> datetime:

    parsed = parse_date(value)

    return datetime.combine(
        parsed,
        time.min,
    )


def end_of_day(
    value: DateInput,
) -> datetime:

    parsed = parse_date(value)

    return datetime.combine(
        parsed,
        time.max,
    )


def get_current_datetime(
    timezone_name: str = DEFAULT_TIMEZONE,
) -> datetime:

    return datetime.now(
        ZoneInfo(timezone_name)
    )


def get_current_date(
    timezone_name: str = DEFAULT_TIMEZONE,
) -> date:

    return get_current_datetime(
        timezone_name
    ).date()
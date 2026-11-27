import calendar
from datetime import datetime, date
import pytz

KOLKATA_TZ = pytz.timezone('Asia/Kolkata')


def get_kolkata_now() -> datetime:
    """Return the current localized datetime in Asia/Kolkata."""
    return datetime.now(KOLKATA_TZ)


def get_kolkata_today() -> date:
    """Return today's date in Asia/Kolkata."""
    return get_kolkata_now().date()


def format_indian_date(dt_or_d) -> str:
    """Format a date or datetime to DD/MM/YYYY."""
    if not dt_or_d:
        return ''
    if isinstance(dt_or_d, datetime):
        return dt_or_d.strftime('%d/%m/%Y')
    if isinstance(dt_or_d, date):
        return dt_or_d.strftime('%d/%m/%Y')
    return str(dt_or_d)


def parse_date_str(date_str: str) -> date:
    """Parse YYYY-MM-DD or DD/MM/YYYY to date object."""
    if not date_str:
        return None
    date_str = date_str.strip()
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Invalid date format: {date_str}. Expected YYYY-MM-DD or DD/MM/YYYY.")


def get_month_date_range(year: int, month: int):
    """
    Return (start_date, end_date) for a given year and month.
    Uses calendar.monthrange to safely account for 28/29/30/31 days and leap years.
    """
    days = calendar.monthrange(year, month)[1]
    start_date = date(year, month, 1)
    end_date = date(year, month, days)
    return start_date, end_date


def get_days_in_month(year: int, month: int) -> int:
    """Return the total number of calendar days in the given month."""
    return calendar.monthrange(year, month)[1]


def get_elapsed_days_in_month(year: int, month: int, current_date: date = None) -> int:
    """
    Return elapsed days in the specified month.
    If the requested month is the current month, returns today's day (at least 1).
    If it's in the past, returns total days in that month.
    If it's in the future, returns 1 to prevent division by zero.
    """
    if current_date is None:
        current_date = get_kolkata_today()

    total_days = get_days_in_month(year, month)

    if year < current_date.year or (year == current_date.year and month < current_date.month):
        # Month has already ended
        return total_days
    elif year == current_date.year and month == current_date.month:
        # Month is currently active
        return max(1, min(current_date.day, total_days))
    else:
        # Month is in the future
        return 1

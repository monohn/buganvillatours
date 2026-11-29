from datetime import datetime, date, timezone, timedelta

# Peru Standard Time (America/Lima, UTC-5, no Daylight Saving Time)
LIMA_TZ = timezone(timedelta(hours=-5))


def now_lima() -> datetime:
    """Return current Lima, Peru wall-clock datetime (naive for SQLite/PostgreSQL consistency)."""
    return datetime.now(LIMA_TZ).replace(tzinfo=None)


def today_lima() -> date:
    """Return today's date in Lima, Peru (UTC-5)."""
    return now_lima().date()


def format_lima_datetime(dt: datetime = None) -> str:
    """Format a Lima datetime as DD/MM/YYYY HH:MM."""
    target = dt or now_lima()
    return target.strftime("%d/%m/%Y %H:%M")


def format_lima_date(d=None) -> str:
    """Format a date/datetime as DD/MM/YYYY in Lima, Peru."""
    target = d or today_lima()
    return target.strftime("%d/%m/%Y")

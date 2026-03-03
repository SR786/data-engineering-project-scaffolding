"""
Splits a date range into daily chunks for backfill processing.
Ensures API calls stay within timeout limits by processing one day at a time.
"""
from datetime import date, timedelta
from typing import Generator


def daily_chunks(start_date: date, end_date: date) -> Generator[date, None, None]:
    """Yields each date from start_date to end_date inclusive."""
    current = start_date
    while current <= end_date:
        yield current
        current += timedelta(days=1)


def chunk_count(start_date: date, end_date: date) -> int:
    return (end_date - start_date).days + 1

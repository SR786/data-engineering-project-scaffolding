"""
Reusable pagination helpers for cursor-based and offset-based APIs.
"""
from typing import Any, Callable, Generator, Optional


def paginate_cursor(
    fetch_fn: Callable[[Optional[str]], tuple[list[dict], Optional[str]]],
) -> Generator[list[dict[str, Any]], None, None]:
    """
    Iterates through cursor-based API pages.
    fetch_fn(cursor) -> (records, next_cursor)
    Yields batches of records until next_cursor is None.
    """
    cursor: Optional[str] = None
    while True:
        records, next_cursor = fetch_fn(cursor)
        if records:
            yield records
        if not next_cursor:
            break
        cursor = next_cursor


def paginate_offset(
    fetch_fn: Callable[[int, int], list[dict]],
    page_size: int = 250,
) -> Generator[list[dict[str, Any]], None, None]:
    """
    Iterates through offset-based API pages.
    fetch_fn(offset, limit) -> records
    Yields batches until an empty page is returned.
    """
    offset = 0
    while True:
        records = fetch_fn(offset, page_size)
        if not records:
            break
        yield records
        if len(records) < page_size:
            break
        offset += page_size

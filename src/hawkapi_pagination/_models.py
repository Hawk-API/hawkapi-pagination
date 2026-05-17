"""Page + CursorPage response models."""

from __future__ import annotations

from typing import Generic, TypeVar

import msgspec

T = TypeVar("T")


class Page(msgspec.Struct, Generic[T]):
    """Offset-paginated page envelope.

    ``total`` and ``pages`` are ``-1`` when the caller opts out of the
    ``SELECT COUNT(*)`` (use ``include_total=False`` in :func:`paginate_query`).
    """

    items: list[T]
    total: int
    page: int
    size: int
    pages: int


class CursorPage(msgspec.Struct, Generic[T]):
    """Cursor-paginated page envelope.

    ``next_cursor`` is the empty string when there are no more pages.
    ``prev_cursor`` is the empty string at the start.
    """

    items: list[T]
    next_cursor: str = ""
    prev_cursor: str = ""


__all__ = ["CursorPage", "Page"]

"""Pagination over in-memory iterables and async generators."""

from __future__ import annotations

from collections.abc import AsyncIterable, Iterable
from typing import Any

from ._models import Page
from ._params import OffsetParams


async def paginate_iterable(
    source: Iterable[Any] | AsyncIterable[Any],
    params: OffsetParams,
) -> Page[Any]:
    """Apply offset pagination to a sync iterable or async iterator.

    For in-memory lists this is O(N) — the entire iterable is consumed so we
    can report a correct total. For an async generator (streaming source), use
    ``paginate_iterable_streamed`` if you need to avoid full materialisation.
    """
    items: list[Any]
    if isinstance(source, AsyncIterable):
        items = [x async for x in source]
    else:
        items = list(source)
    total = len(items)
    start = params.offset
    end = start + params.size
    slice_ = items[start:end]
    pages = (total + params.size - 1) // params.size if params.size else 0
    return Page(items=slice_, total=total, page=params.page, size=params.size, pages=pages)


__all__ = ["paginate_iterable"]

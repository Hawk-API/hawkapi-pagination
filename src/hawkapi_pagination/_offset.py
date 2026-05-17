"""Offset pagination over SQLAlchemy queries."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import func, select

from ._models import Page
from ._params import OffsetParams

if TYPE_CHECKING:  # pragma: no cover
    from sqlalchemy import Select
    from sqlalchemy.ext.asyncio import AsyncSession


async def paginate_query(
    session: AsyncSession,
    stmt: Select[Any],
    params: OffsetParams,
    *,
    include_total: bool = True,
) -> Page[Any]:
    """Apply ``LIMIT/OFFSET`` and optionally compute ``COUNT(*)``.

    When ``include_total=False``, ``total`` and ``pages`` are ``-1``. Use that
    on tables where the count is expensive (millions of rows) — callers that
    only need "is there a next page" can compare ``len(items)`` to ``size``.
    """
    rows = (await session.execute(stmt.offset(params.offset).limit(params.limit))).scalars().all()
    if not include_total:
        return Page(items=list(rows), total=-1, page=params.page, size=params.size, pages=-1)
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int((await session.execute(count_stmt)).scalar() or 0)
    pages = (total + params.size - 1) // params.size if params.size else 0
    return Page(items=list(rows), total=total, page=params.page, size=params.size, pages=pages)


__all__ = ["paginate_query"]

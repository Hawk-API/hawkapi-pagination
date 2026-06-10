"""Pagination params + DI helpers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class OffsetParams:
    """``?page=N&size=M`` style. Clamps ``size`` to ``max_size``.

    ``page`` is bounded by ``max_page`` to keep the computed OFFSET from
    growing without limit (a huge ``?page`` would force a full table scan — DoS).
    """

    page: int = 1
    size: int = 50
    max_size: int = 200
    max_page: int = 10_000

    def __post_init__(self) -> None:
        if self.page < 1:
            raise ValueError(f"page must be >= 1, got {self.page}")
        if self.size < 1:
            raise ValueError(f"size must be >= 1, got {self.size}")
        if self.max_size < 1:
            raise ValueError(f"max_size must be >= 1, got {self.max_size}")
        if self.max_page < 1:
            raise ValueError(f"max_page must be >= 1, got {self.max_page}")
        if self.page > self.max_page:
            raise ValueError(f"page must be <= {self.max_page}, got {self.page}")
        if self.size > self.max_size:
            self.size = self.max_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size

    @property
    def limit(self) -> int:
        return self.size


@dataclass(slots=True)
class CursorParams:
    """Cursor + size. Cursor is opaque; empty means "start"."""

    cursor: str = ""
    size: int = 50
    max_size: int = 200

    def __post_init__(self) -> None:
        if self.size < 1:
            raise ValueError(f"size must be >= 1, got {self.size}")
        if self.max_size < 1:
            raise ValueError(f"max_size must be >= 1, got {self.max_size}")
        if self.size > self.max_size:
            self.size = self.max_size


def pagination_params(
    page: int = 1,
    size: int = 50,
    *,
    max_size: int = 200,
    max_page: int = 10_000,
) -> OffsetParams:
    """DI helper for offset pagination. Use as ``Depends(pagination_params)``."""
    return OffsetParams(page=page, size=size, max_size=max_size, max_page=max_page)


def cursor_params(
    cursor: str = "",
    size: int = 50,
    *,
    max_size: int = 200,
) -> CursorParams:
    """DI helper for cursor pagination. Use as ``Depends(cursor_params)``."""
    return CursorParams(cursor=cursor, size=size, max_size=max_size)


__all__ = ["CursorParams", "OffsetParams", "cursor_params", "pagination_params"]

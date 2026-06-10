"""OffsetParams + CursorParams + DI helpers."""

from __future__ import annotations

import pytest

from hawkapi_pagination import CursorParams, OffsetParams, cursor_params, pagination_params


def test_offset_defaults() -> None:
    p = OffsetParams()
    assert p.page == 1
    assert p.size == 50
    assert p.offset == 0
    assert p.limit == 50


def test_offset_clamps_size_to_max() -> None:
    p = OffsetParams(page=1, size=10_000, max_size=100)
    assert p.size == 100


def test_offset_rejects_negative_page() -> None:
    with pytest.raises(ValueError, match="page"):
        OffsetParams(page=0)
    with pytest.raises(ValueError, match="page"):
        OffsetParams(page=-1)


def test_offset_rejects_non_positive_size() -> None:
    with pytest.raises(ValueError, match="size"):
        OffsetParams(size=0)
    with pytest.raises(ValueError, match="size"):
        OffsetParams(size=-1)


def test_offset_rejects_page_above_max_page() -> None:
    """A huge page would force an enormous OFFSET / table scan (DoS)."""
    with pytest.raises(ValueError, match="page must be <="):
        OffsetParams(page=2_147_483_647)
    with pytest.raises(ValueError, match="page must be <="):
        OffsetParams(page=11, max_page=10)
    # At the boundary it is accepted.
    assert OffsetParams(page=10, max_page=10).page == 10


def test_offset_offset_computation() -> None:
    p = OffsetParams(page=3, size=20)
    assert p.offset == 40


def test_cursor_defaults() -> None:
    p = CursorParams()
    assert p.cursor == ""
    assert p.size == 50


def test_cursor_clamps_size() -> None:
    p = CursorParams(size=999, max_size=100)
    assert p.size == 100


def test_pagination_params_di_helper() -> None:
    p = pagination_params(page=2, size=20)
    assert p.page == 2 and p.size == 20


def test_cursor_params_di_helper() -> None:
    p = cursor_params(cursor="abc", size=20)
    assert p.cursor == "abc" and p.size == 20

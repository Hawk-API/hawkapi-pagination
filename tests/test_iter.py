"""paginate_iterable — sync iterable + async generator."""

from __future__ import annotations

from collections.abc import AsyncIterator

from hawkapi_pagination import OffsetParams, paginate_iterable


async def test_list_first_page() -> None:
    p = await paginate_iterable(list(range(100)), OffsetParams(page=1, size=10))
    assert p.items == list(range(10))
    assert p.total == 100
    assert p.pages == 10


async def test_list_middle_page() -> None:
    p = await paginate_iterable(list(range(100)), OffsetParams(page=3, size=10))
    assert p.items == list(range(20, 30))


async def test_list_past_end_returns_empty() -> None:
    p = await paginate_iterable(list(range(10)), OffsetParams(page=5, size=10))
    assert p.items == []
    assert p.total == 10


async def test_async_generator_source() -> None:
    async def gen() -> AsyncIterator[int]:
        for i in range(7):
            yield i

    p = await paginate_iterable(gen(), OffsetParams(page=1, size=3))
    assert p.items == [0, 1, 2]
    assert p.total == 7
    assert p.pages == 3


async def test_size_cap_respected() -> None:
    p = await paginate_iterable(list(range(500)), OffsetParams(page=1, size=10_000, max_size=200))
    assert len(p.items) == 200
    assert p.size == 200

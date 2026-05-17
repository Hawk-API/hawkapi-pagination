"""paginate_cursor — end-to-end against in-memory SQLite."""

from __future__ import annotations

import pytest
from hawkapi_sqlalchemy import Base, temporary_database
from sqlalchemy import Integer, String, select
from sqlalchemy.orm import Mapped, mapped_column

from hawkapi_pagination import CursorParams, paginate_cursor


class Item(Base):
    __tablename__ = "items_cursor"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


SECRET = "z" * 64


@pytest.fixture
async def session():
    async with temporary_database(Base.metadata) as db:
        async with db.session() as sess:
            sess.add_all([Item(name=f"item-{i}") for i in range(1, 11)])  # 10 rows
        async with db.session() as sess:
            yield sess


async def test_first_page_emits_next_cursor(session) -> None:
    page = await paginate_cursor(
        session,
        select(Item),
        order_by=Item.id,
        params=CursorParams(size=3),
        cursor_secret=SECRET,
        endpoint="/items",
    )
    assert [i.id for i in page.items] == [1, 2, 3]
    assert page.next_cursor != ""


async def test_walking_cursor_returns_subsequent_pages(session) -> None:
    page = await paginate_cursor(
        session,
        select(Item),
        order_by=Item.id,
        params=CursorParams(size=3),
        cursor_secret=SECRET,
        endpoint="/items",
    )
    page = await paginate_cursor(
        session,
        select(Item),
        order_by=Item.id,
        params=CursorParams(cursor=page.next_cursor, size=3),
        cursor_secret=SECRET,
        endpoint="/items",
    )
    assert [i.id for i in page.items] == [4, 5, 6]


async def test_last_page_has_no_next_cursor(session) -> None:
    # 10 rows / 3 per page → pages 4, 7, 10 — the 4th page (10) has only 1 row.
    cursor = ""
    page_ids: list[int] = []
    for _ in range(5):  # safety bound
        page = await paginate_cursor(
            session,
            select(Item),
            order_by=Item.id,
            params=CursorParams(cursor=cursor, size=3),
            cursor_secret=SECRET,
            endpoint="/items",
        )
        page_ids.extend(i.id for i in page.items)
        if not page.next_cursor:
            break
        cursor = page.next_cursor
    assert page_ids == list(range(1, 11))


async def test_descending_direction(session) -> None:
    page = await paginate_cursor(
        session,
        select(Item),
        order_by=Item.id,
        params=CursorParams(size=3),
        cursor_secret=SECRET,
        endpoint="/items",
        direction="desc",
    )
    assert [i.id for i in page.items] == [10, 9, 8]

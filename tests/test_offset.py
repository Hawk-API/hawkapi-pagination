"""paginate_query — SQLAlchemy offset pagination."""

from __future__ import annotations

import pytest
from hawkapi_sqlalchemy import Base, temporary_database
from sqlalchemy import Integer, String, select
from sqlalchemy.orm import Mapped, mapped_column

from hawkapi_pagination import OffsetParams, paginate_query


class Todo(Base):
    __tablename__ = "todos_offset"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)


@pytest.fixture
async def session():
    async with temporary_database(Base.metadata) as db:
        async with db.session() as sess:
            sess.add_all([Todo(title=f"todo-{i}") for i in range(1, 26)])
        async with db.session() as sess:
            yield sess


async def test_first_page(session) -> None:
    page = await paginate_query(session, select(Todo), OffsetParams(page=1, size=10))
    assert len(page.items) == 10
    assert page.total == 25
    assert page.pages == 3
    assert page.page == 1
    assert page.size == 10


async def test_last_partial_page(session) -> None:
    page = await paginate_query(session, select(Todo), OffsetParams(page=3, size=10))
    assert len(page.items) == 5


async def test_include_total_false_skips_count(session) -> None:
    page = await paginate_query(
        session, select(Todo), OffsetParams(page=1, size=10), include_total=False
    )
    assert page.total == -1
    assert page.pages == -1
    assert len(page.items) == 10

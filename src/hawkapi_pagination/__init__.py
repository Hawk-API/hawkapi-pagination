"""hawkapi-pagination — pagination helpers for HawkAPI.

Two strategies:
- **Offset** (``?page=N&size=M``) — `Page[T]` with `items/total/page/size/pages`.
- **Cursor** — HMAC-signed opaque cursor with endpoint binding + TTL;
  `CursorPage[T]` with `items/next_cursor`. Resistant to skips/dupes under
  concurrent writes; the right choice for large tables.

SQLAlchemy integration via ``[sqlalchemy]`` extra. In-memory iterable
pagination for non-SQL data sources.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from ._cursor import paginate_cursor, sign_cursor, verify_cursor
from ._iter import paginate_iterable
from ._models import CursorPage, Page
from ._offset import paginate_query
from ._params import CursorParams, OffsetParams, cursor_params, pagination_params

try:
    __version__ = version("hawkapi-pagination")
except PackageNotFoundError:  # pragma: no cover - running from a source tree without install
    __version__ = "0.0.0"

__all__ = [
    "CursorPage",
    "CursorParams",
    "OffsetParams",
    "Page",
    "__version__",
    "cursor_params",
    "paginate_cursor",
    "paginate_iterable",
    "paginate_query",
    "pagination_params",
    "sign_cursor",
    "verify_cursor",
]

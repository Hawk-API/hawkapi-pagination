"""Cursor pagination — HMAC-signed opaque cursors.

The cursor encodes ``{"k": <last_pk_value>, "d": "asc"|"desc", "e": <endpoint>, "iat": <ts>}``
plus an HMAC-SHA256 over the JSON. Endpoint binding prevents replay across
different routes. ``iat`` enables TTL enforcement.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import TYPE_CHECKING, Any

from ._models import CursorPage
from ._params import CursorParams

if TYPE_CHECKING:  # pragma: no cover
    from sqlalchemy import Select
    from sqlalchemy.ext.asyncio import AsyncSession


_DEFAULT_TTL_SECONDS = 3600
_MIN_SECRET_LEN = 32
_CLOCK_SKEW_TOLERANCE = 60


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _ub64(data: str) -> bytes:
    padding = 4 - (len(data) % 4)
    if padding != 4:
        data = data + ("=" * padding)
    return base64.urlsafe_b64decode(data.encode("ascii"))


def sign_cursor(
    *,
    last_value: Any,
    direction: str,
    endpoint: str,
    secret: str,
) -> str:
    """Mint a signed cursor token."""
    if len(secret) < _MIN_SECRET_LEN:
        raise ValueError(
            f"cursor_secret must be at least {_MIN_SECRET_LEN} characters; got {len(secret)}"
        )
    if direction not in ("asc", "desc"):
        raise ValueError(f"direction must be 'asc' or 'desc'; got {direction!r}")
    payload = {
        "k": last_value,
        "d": direction,
        "e": endpoint,
        "iat": int(time.time()),
    }
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    sig = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()
    return f"{_b64(body)}.{_b64(sig)}"


def verify_cursor(
    token: str,
    *,
    secret: str,
    endpoint: str,
    direction: str | None = None,
    ttl: int = _DEFAULT_TTL_SECONDS,
) -> Any:
    """Validate a cursor and return ``last_value``.

    Raises ``ValueError`` on tampering, expiry, wrong endpoint, or — when
    ``direction`` is supplied — a direction mismatch.
    """
    if len(secret) < _MIN_SECRET_LEN:
        raise ValueError(
            f"cursor_secret must be at least {_MIN_SECRET_LEN} characters; got {len(secret)}"
        )
    try:
        body_b64, sig_b64 = token.split(".", 1)
        body_bytes = _ub64(body_b64)
        sig = _ub64(sig_b64)
    except (ValueError, TypeError) as exc:
        raise ValueError("malformed cursor") from exc
    expected = hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).digest()
    if not hmac.compare_digest(expected, sig):
        raise ValueError("cursor signature mismatch")
    try:
        payload = json.loads(body_bytes)
    except ValueError as exc:
        raise ValueError("cursor payload is not JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("cursor payload is not an object")
    if payload.get("e") != endpoint:
        raise ValueError("cursor endpoint mismatch")
    if direction is not None and payload.get("d") != direction:
        raise ValueError("cursor direction mismatch")
    try:
        iat = int(payload.get("iat", 0) or 0)
    except (ValueError, TypeError) as exc:
        raise ValueError("malformed cursor: invalid iat") from exc
    now = int(time.time())
    if iat <= 0:
        raise ValueError("cursor expired")
    if iat > now + _CLOCK_SKEW_TOLERANCE:
        # A future-dated ``iat`` would otherwise produce a negative ``now - iat``
        # and bypass the TTL check indefinitely (CWE-294 replay-resistance gap).
        raise ValueError("cursor iat is in the future")
    if (now - iat) > ttl:
        raise ValueError("cursor expired")
    return payload.get("k")


async def paginate_cursor(
    session: AsyncSession,
    stmt: Select[Any],
    *,
    order_by: Any,
    params: CursorParams,
    cursor_secret: str,
    endpoint: str,
    direction: str = "asc",
    ttl: int = _DEFAULT_TTL_SECONDS,
) -> CursorPage[Any]:
    """Cursor-paginate ``stmt`` keyed on ``order_by``.

    ``order_by`` MUST be a column (or column-like expression) whose values are
    unique and sortable — typically the primary key. The cursor encodes the
    last seen value; the next page starts strictly after it.
    """
    if direction not in ("asc", "desc"):
        raise ValueError(f"direction must be 'asc' or 'desc'; got {direction!r}")
    if getattr(order_by, "key", None) is None:
        # SQL expressions like ``func.lower(Item.name)`` have ``.key = None``,
        # which breaks ``getattr(items[-1], order_by.key)`` below. Fail fast
        # with an actionable message instead of an opaque TypeError.
        raise ValueError(
            "order_by must be a mapped column with a .key attribute (e.g. Item.id); "
            "SQL expressions like func.lower(...) are not supported"
        )

    # Anchor: decode the incoming cursor (if any) and apply the WHERE.
    if params.cursor:
        last = verify_cursor(
            params.cursor,
            secret=cursor_secret,
            endpoint=endpoint,
            direction=direction,
            ttl=ttl,
        )
        stmt = stmt.where(order_by > last) if direction == "asc" else stmt.where(order_by < last)

    stmt = stmt.order_by(order_by.asc() if direction == "asc" else order_by.desc())
    # Fetch ``size + 1`` so we can detect whether a next page exists without
    # a separate COUNT.
    stmt = stmt.limit(params.size + 1)
    rows = list((await session.execute(stmt)).scalars().all())

    has_more = len(rows) > params.size
    items = rows[: params.size]
    next_cursor = ""
    if has_more and items:
        last_value = getattr(items[-1], order_by.key)
        next_cursor = sign_cursor(
            last_value=last_value,
            direction=direction,
            endpoint=endpoint,
            secret=cursor_secret,
        )
    return CursorPage(items=items, next_cursor=next_cursor, prev_cursor="")


__all__ = ["paginate_cursor", "sign_cursor", "verify_cursor"]

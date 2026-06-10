# Changelog

## 0.1.2 — 2026-06-10

- Marked as Production/Stable. The API has been stable across releases and is supported for production use.

## 0.1.1 — 2026-06-10

Security hardening:

- Offset pagination enforces a `max_page` bound (default 10,000), preventing an enormous `OFFSET` from triggering a full table scan / DoS (CWE-770).

## 0.1.0 — 2026-05-17

Initial release.

Security review applied before ship:

- `cursor_secret` minimum length enforced (32 chars) in both `sign_cursor` and `verify_cursor`.
- Future-dated `iat` (CWE-294) rejected — a cursor with `iat` ahead of `now + 60s` would otherwise bypass TTL indefinitely via negative elapsed time.
- Direction-mismatch replay rejected — `verify_cursor(..., direction=)` rejects cursors minted for the opposite direction; `paginate_cursor` plumbs the call-site direction through automatically.
- `order_by` SQL-expression guard — passing `func.lower(...)` (which has `.key=None`) used to raise an opaque `TypeError`; now surfaces as a clear `ValueError` at the API boundary.
- Non-numeric `iat` payload values surface as `malformed cursor` instead of leaking the raw `int()` exception.

Features:

- `OffsetParams` / `CursorParams` with `max_size` cap (default 200) and negative-int guards.
- `pagination_params` / `cursor_params` DI helpers — drop into `Depends()` in any handler.
- `Page[T]` + `CursorPage[T]` response models (`msgspec.Struct`, generic).
- `paginate_query(session, stmt, params, include_total=True)` — SQLAlchemy offset pagination with optional `COUNT(*)` skip.
- `paginate_cursor(session, stmt, order_by=..., params=..., cursor_secret=..., endpoint=...)` — cursor pagination with HMAC-signed tokens, endpoint binding, and 1-hour TTL.
- `paginate_iterable` — pagination over in-memory iterables and async generators.
- `sign_cursor` / `verify_cursor` — primitives for callers building their own pagination.
- Extras: `[sqlalchemy]` (sqlalchemy + hawkapi-sqlalchemy for the offset/cursor helpers).

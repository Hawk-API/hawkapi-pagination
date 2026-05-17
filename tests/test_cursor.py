"""Cursor sign/verify + endpoint binding + TTL."""

from __future__ import annotations

import time

import pytest

from hawkapi_pagination import sign_cursor, verify_cursor

SECRET = "x" * 64
ENDPOINT = "/api/items"


def test_roundtrip() -> None:
    token = sign_cursor(last_value=42, direction="asc", endpoint=ENDPOINT, secret=SECRET)
    assert verify_cursor(token, secret=SECRET, endpoint=ENDPOINT) == 42


def test_tampered_signature_rejected() -> None:
    token = sign_cursor(last_value=42, direction="asc", endpoint=ENDPOINT, secret=SECRET)
    body, _sig = token.rsplit(".", 1)
    bad = body + "." + ("A" * 43)
    with pytest.raises(ValueError, match="signature"):
        verify_cursor(bad, secret=SECRET, endpoint=ENDPOINT)


def test_different_secret_rejected() -> None:
    token = sign_cursor(last_value=42, direction="asc", endpoint=ENDPOINT, secret=SECRET)
    with pytest.raises(ValueError, match="signature"):
        verify_cursor(token, secret="y" * 64, endpoint=ENDPOINT)


def test_endpoint_mismatch_rejected() -> None:
    """Regression: a cursor minted for one route must not be replayable on another."""
    token = sign_cursor(last_value=42, direction="asc", endpoint="/api/items", secret=SECRET)
    with pytest.raises(ValueError, match="endpoint"):
        verify_cursor(token, secret=SECRET, endpoint="/api/users")


def test_expired_cursor_rejected() -> None:
    token = sign_cursor(last_value=42, direction="asc", endpoint=ENDPOINT, secret=SECRET)
    # Force an old iat by editing the payload's iat in-place.
    import base64
    import json

    body_b64, sig_b64 = token.split(".")
    pad = 4 - (len(body_b64) % 4)
    if pad != 4:
        body_b64 += "=" * pad
    payload = json.loads(base64.urlsafe_b64decode(body_b64))
    payload["iat"] = int(time.time()) - 7200
    body_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    new_b64 = base64.urlsafe_b64encode(body_bytes).rstrip(b"=").decode("ascii")
    # Re-sign with the same secret so the failure is TTL, not signature.
    import hashlib
    import hmac as _hmac

    new_sig = _hmac.new(SECRET.encode(), body_bytes, hashlib.sha256).digest()
    new_token = f"{new_b64}.{base64.urlsafe_b64encode(new_sig).rstrip(b'=').decode('ascii')}"
    with pytest.raises(ValueError, match="expired"):
        verify_cursor(new_token, secret=SECRET, endpoint=ENDPOINT, ttl=3600)


def test_malformed_token_rejected() -> None:
    with pytest.raises(ValueError, match="malformed"):
        verify_cursor("not-a-token", secret=SECRET, endpoint=ENDPOINT)


def test_sign_requires_min_secret_length() -> None:
    """Regression: secrets shorter than 32 characters are unsafe for HMAC-SHA256."""
    with pytest.raises(ValueError, match="32 characters"):
        sign_cursor(last_value=1, direction="asc", endpoint=ENDPOINT, secret="")
    with pytest.raises(ValueError, match="32 characters"):
        sign_cursor(last_value=1, direction="asc", endpoint=ENDPOINT, secret="too-short")


def test_verify_requires_min_secret_length() -> None:
    with pytest.raises(ValueError, match="32 characters"):
        verify_cursor("any", secret="", endpoint=ENDPOINT)
    with pytest.raises(ValueError, match="32 characters"):
        verify_cursor("any", secret="short", endpoint=ENDPOINT)


def test_invalid_direction_rejected() -> None:
    with pytest.raises(ValueError, match="direction"):
        sign_cursor(last_value=1, direction="bogus", endpoint=ENDPOINT, secret=SECRET)


def test_future_dated_iat_rejected() -> None:
    """Regression: an ``iat`` in the future must not bypass TTL indefinitely
    via negative ``elapsed = now - iat`` (CWE-294)."""
    import base64
    import hashlib
    import hmac as _hmac
    import json

    payload = {
        "k": 1,
        "d": "asc",
        "e": ENDPOINT,
        "iat": int(time.time()) + 9_999_999,
    }
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    sig = _hmac.new(SECRET.encode(), body, hashlib.sha256).digest()
    token = (
        f"{base64.urlsafe_b64encode(body).rstrip(b'=').decode('ascii')}"
        f".{base64.urlsafe_b64encode(sig).rstrip(b'=').decode('ascii')}"
    )
    with pytest.raises(ValueError, match="future"):
        verify_cursor(token, secret=SECRET, endpoint=ENDPOINT)


def test_direction_mismatch_rejected_when_passed() -> None:
    """Regression: a cursor minted for ``asc`` must not be replayable as ``desc``."""
    token = sign_cursor(last_value=42, direction="asc", endpoint=ENDPOINT, secret=SECRET)
    # Back-compat: without ``direction=``, the cursor is still accepted.
    assert verify_cursor(token, secret=SECRET, endpoint=ENDPOINT) == 42
    # With ``direction=desc``, it must be rejected.
    with pytest.raises(ValueError, match="direction"):
        verify_cursor(token, secret=SECRET, endpoint=ENDPOINT, direction="desc")


def test_malformed_iat_rejected() -> None:
    """Regression: non-numeric ``iat`` surfaces as a ``malformed cursor`` error
    rather than a raw ``int()`` exception leaking out of the library."""
    import base64
    import hashlib
    import hmac as _hmac
    import json

    payload = {"k": 1, "d": "asc", "e": ENDPOINT, "iat": "not-a-number"}
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    sig = _hmac.new(SECRET.encode(), body, hashlib.sha256).digest()
    token = (
        f"{base64.urlsafe_b64encode(body).rstrip(b'=').decode('ascii')}"
        f".{base64.urlsafe_b64encode(sig).rstrip(b'=').decode('ascii')}"
    )
    with pytest.raises(ValueError, match="malformed cursor"):
        verify_cursor(token, secret=SECRET, endpoint=ENDPOINT)

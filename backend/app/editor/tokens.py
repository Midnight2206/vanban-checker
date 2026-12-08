"""HMAC access tokens bound to one file id and a short expiry."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time

_MIN_TTL = 60
_MAX_TTL = 2 * 60 * 60
_DEFAULT_TTL = 30 * 60


def token_ttl() -> int:
    raw = os.environ.get("WOPI_TOKEN_TTL", str(_DEFAULT_TTL)).strip()
    try:
        value = int(raw)
    except ValueError:
        return _DEFAULT_TTL
    return min(max(value, _MIN_TTL), _MAX_TTL)


def wopi_secret() -> str:
    return os.environ.get("WOPI_SECRET", "").strip()


def issue_token(file_id: str, secret: str, *, now: int | None = None, ttl: int | None = None) -> tuple[str, int]:
    issued_at = int(time.time()) if now is None else now
    lifetime = token_ttl() if ttl is None else ttl
    expires_at = issued_at + lifetime
    body = f"{file_id}.{expires_at}".encode()
    signature = hmac.new(secret.encode(), body, hashlib.sha256).digest()
    token = _encode(body) + "." + _encode(signature)
    return token, expires_at


def file_id_from_token(token: str, secret: str, *, now: int | None = None) -> str | None:
    """Return the bound file id, or None when the token is missing, forged, or expired."""
    if not token or not secret or token.count(".") != 1:
        return None
    body_b64, sig_b64 = token.split(".", 1)
    try:
        body = _decode(body_b64)
        signature = _decode(sig_b64)
    except (ValueError, TypeError):
        return None
    expected = hmac.new(secret.encode(), body, hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        file_id, expires_raw = body.decode().rsplit(".", 1)
        expires_at = int(expires_raw)
    except (UnicodeError, ValueError):
        return None
    current = int(time.time()) if now is None else now
    if expires_at <= current or not file_id:
        return None
    return file_id


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)

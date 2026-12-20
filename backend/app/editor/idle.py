"""Idle phases for one editor session. The server owns the deadline."""

from __future__ import annotations

from app.editor.settings import EditorSettings
from app.editor.store import StoredFile

# After the deadline the browser can still save once. Then the session closes.
IDLE_GRACE_SECONDS = 20


def phase_of(
    *,
    now: float,
    last_activity_at: float,
    closed: bool,
    idle_seconds: int,
    warn_seconds: int,
) -> str:
    if closed:
        return "closed"
    if idle_seconds <= 0:
        return "open"
    elapsed = int(now) - int(last_activity_at)
    if elapsed >= idle_seconds + IDLE_GRACE_SECONDS:
        return "closed"
    if elapsed >= idle_seconds:
        return "due"
    warn = min(warn_seconds, idle_seconds)
    if elapsed >= idle_seconds - warn:
        return "warning"
    return "open"


def status_payload(*, now: float, stored: StoredFile, settings: EditorSettings) -> dict:
    phase = phase_of(
        now=now,
        last_activity_at=stored.last_activity_at,
        closed=stored.closed,
        idle_seconds=settings.idle_seconds,
        warn_seconds=settings.warn_seconds,
    )
    deadline = None if settings.idle_seconds <= 0 else int(stored.last_activity_at) + settings.idle_seconds
    remaining = None
    if deadline is not None and phase != "closed":
        remaining = max(0, deadline - int(now))
    warn = min(settings.warn_seconds, settings.idle_seconds) if settings.idle_seconds else 0
    return {
        "open": phase != "closed",
        "phase": phase,
        "server_now": int(now),
        "last_activity_at": int(stored.last_activity_at),
        "idle_seconds": settings.idle_seconds,
        "warn_seconds": warn,
        "idle_deadline": deadline,
        "remaining_seconds": remaining,
        "autosave": settings.autosave,
        "autosave_seconds": settings.autosave_seconds,
    }

"""Editor autosave and idle settings. Stored beside session files, never document text."""

from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass
from pathlib import Path

from app.editor.store import storage_dir

_MIN_AUTOSAVE = 15
_MAX_AUTOSAVE = 300
_MIN_IDLE = 60
_MAX_IDLE = 3600
_MIN_WARN = 15
_MAX_WARN = 180


class SettingsError(ValueError):
    pass


@dataclass(frozen=True)
class EditorSettings:
    autosave: bool = True
    autosave_seconds: int = 60
    idle_seconds: int = 900
    warn_seconds: int = 60


def settings_dict(settings: EditorSettings) -> dict:
    return {
        "autosave": settings.autosave,
        "autosave_seconds": settings.autosave_seconds,
        "idle_seconds": settings.idle_seconds,
        "warn_seconds": settings.warn_seconds,
    }


def parse_settings(payload: object) -> EditorSettings:
    if not isinstance(payload, dict):
        raise SettingsError("shape")
    autosave = payload.get("autosave", True)
    if not isinstance(autosave, bool):
        raise SettingsError("autosave")
    try:
        autosave_seconds = payload.get("autosave_seconds", 60)
        idle_seconds = payload.get("idle_seconds", 900)
        warn_seconds = payload.get("warn_seconds", 60)
        if isinstance(autosave_seconds, bool) or isinstance(idle_seconds, bool) or isinstance(warn_seconds, bool):
            raise SettingsError("bool")
        autosave_seconds = int(autosave_seconds)
        idle_seconds = int(idle_seconds)
        warn_seconds = int(warn_seconds)
    except (TypeError, ValueError) as exc:
        raise SettingsError("type") from exc
    if not _MIN_AUTOSAVE <= autosave_seconds <= _MAX_AUTOSAVE:
        raise SettingsError("autosave_seconds")
    if idle_seconds != 0 and not _MIN_IDLE <= idle_seconds <= _MAX_IDLE:
        raise SettingsError("idle_seconds")
    if not _MIN_WARN <= warn_seconds <= _MAX_WARN:
        raise SettingsError("warn_seconds")
    if idle_seconds and warn_seconds > idle_seconds:
        raise SettingsError("warn_seconds")
    return EditorSettings(
        autosave=autosave,
        autosave_seconds=autosave_seconds,
        idle_seconds=idle_seconds,
        warn_seconds=warn_seconds,
    )


_lock = threading.Lock()
_cache: EditorSettings | None = None
_root: str | None = None


def _read(root: Path) -> EditorSettings:
    path = root / "settings.json"
    if not path.is_file():
        return EditorSettings()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return parse_settings(payload)
    except (OSError, ValueError, SettingsError):
        return EditorSettings()


def get_settings() -> EditorSettings:
    global _cache, _root
    root = str(storage_dir())
    with _lock:
        if _cache is not None and _root == root:
            return _cache
        _cache = _read(Path(root))
        _root = root
        return _cache


def save_settings(settings: EditorSettings) -> EditorSettings:
    global _cache, _root
    root = storage_dir()
    root.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(root, 0o700)
    except OSError:
        pass
    path = root / "settings.json"
    path.write_text(json.dumps(settings_dict(settings)), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    with _lock:
        _cache = settings
        _root = str(root)
    return settings

"""Temp files for the editor. Cleaned by age. Contents are not logged."""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, replace
from pathlib import Path

from app.editor import clock
from app.limits import MAX_UPLOAD_BYTES

FILE_ID_RE = re.compile(r"^[a-f0-9]{32}$")
_MAX_FILES = 30
_NAME_LIMIT = 180


@dataclass
class StoredFile:
    file_id: str
    name: str
    version: str
    size: int
    updated_at: float
    origin: str = ""
    last_activity_at: float = 0
    closed: bool = False


class EditorStore:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.root, 0o700)
        except OSError:
            pass
        self._lock = threading.Lock()

    def create(self, name: str, content: bytes, *, max_age: float, origin: str = "") -> StoredFile:
        if len(content) > MAX_UPLOAD_BYTES:
            raise ValueError("size")
        with self._lock:
            self._cleanup_locked(max_age)
            self._trim_locked()
            file_id = uuid.uuid4().hex
            folder = self.root / file_id
            folder.mkdir(mode=0o700)
            self._write_body(folder / "body", content)
            stored = StoredFile(
                file_id=file_id,
                name=safe_filename(name),
                version="1",
                size=len(content),
                updated_at=time.time(),
                origin=origin,
                last_activity_at=clock.now(),
                closed=False,
            )
            self._write_meta(folder, stored)
            return stored

    def stat(self, file_id: str) -> StoredFile | None:
        folder = self._folder(file_id)
        if folder is None:
            return None
        return self._read_meta(folder)

    def read(self, file_id: str) -> tuple[StoredFile, bytes] | None:
        folder = self._folder(file_id)
        if folder is None:
            return None
        meta = self._read_meta(folder)
        body = folder / "body"
        if meta is None or not body.is_file():
            return None
        return meta, body.read_bytes()

    def touch(self, file_id: str, when: float) -> StoredFile | None:
        folder = self._folder(file_id)
        if folder is None:
            return None
        with self._lock:
            current = self._read_meta(folder)
            if current is None or current.closed:
                return None
            stored = replace(current, last_activity_at=when)
            self._write_meta(folder, stored)
            return stored

    def mark_closed(self, file_id: str) -> StoredFile | None:
        folder = self._folder(file_id)
        if folder is None:
            return None
        with self._lock:
            current = self._read_meta(folder)
            if current is None:
                return None
            if current.closed:
                return current
            stored = replace(current, closed=True)
            self._write_meta(folder, stored)
            return stored

    def overwrite(self, file_id: str, content: bytes) -> StoredFile | None:
        if len(content) > MAX_UPLOAD_BYTES:
            raise ValueError("size")
        folder = self._folder(file_id)
        if folder is None:
            return None
        with self._lock:
            current = self._read_meta(folder)
            if current is None or current.closed:
                return None
            self._write_body(folder / "body", content)
            try:
                version = str(int(current.version) + 1)
            except ValueError:
                version = "2"
            stored = StoredFile(
                file_id=file_id,
                name=current.name,
                version=version,
                size=len(content),
                updated_at=time.time(),
                origin=current.origin,
                last_activity_at=current.last_activity_at,
                closed=False,
            )
            self._write_meta(folder, stored)
            return stored

    def cleanup(self, max_age: float) -> None:
        with self._lock:
            self._cleanup_locked(max_age)

    def _folder(self, file_id: str) -> Path | None:
        if not FILE_ID_RE.fullmatch(file_id):
            return None
        folder = self.root / file_id
        if not folder.is_dir():
            return None
        return folder

    def _cleanup_locked(self, max_age: float) -> None:
        cutoff = time.time() - max_age
        if not self.root.is_dir():
            return
        for child in self.root.iterdir():
            if not FILE_ID_RE.fullmatch(child.name) or not child.is_dir():
                continue
            try:
                updated = child.stat().st_mtime
            except OSError:
                continue
            if updated < cutoff:
                self._remove_folder(child)

    def _trim_locked(self) -> None:
        folders = [child for child in self.root.iterdir() if child.is_dir() and FILE_ID_RE.fullmatch(child.name)]
        if len(folders) < _MAX_FILES:
            return
        folders.sort(key=lambda path: path.stat().st_mtime)
        for child in folders[: len(folders) - _MAX_FILES + 1]:
            self._remove_folder(child)

    def _remove_folder(self, folder: Path) -> None:
        for child in folder.iterdir():
            child.unlink(missing_ok=True)
        folder.rmdir()

    def _write_body(self, path: Path, content: bytes) -> None:
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(path, flags, 0o600)
        try:
            os.write(fd, content)
        finally:
            os.close(fd)

    def _write_meta(self, folder: Path, stored: StoredFile) -> None:
        payload = {
            "name": stored.name,
            "version": stored.version,
            "size": stored.size,
            "updated_at": stored.updated_at,
            "origin": stored.origin,
            "last_activity_at": stored.last_activity_at,
            "closed": stored.closed,
        }
        path = folder / "meta.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        os.chmod(path, 0o600)
        os.utime(folder, (stored.updated_at, stored.updated_at))

    def _read_meta(self, folder: Path) -> StoredFile | None:
        path = folder / "meta.json"
        if not path.is_file():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            updated_at = float(payload.get("updated_at") or 0)
            return StoredFile(
                file_id=folder.name,
                name=safe_filename(str(payload.get("name") or "vanban.docx")),
                version=str(payload.get("version") or "1"),
                size=int(payload.get("size") or 0),
                updated_at=updated_at,
                origin=str(payload.get("origin") or ""),
                last_activity_at=float(payload.get("last_activity_at") or updated_at),
                closed=payload.get("closed") is True,
            )
        except (OSError, ValueError, TypeError):
            return None


def safe_filename(name: str) -> str:
    base = name.replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = "".join(ch for ch in base if ch.isprintable() and ch not in {'"', "\\", "/"})
    cleaned = cleaned.strip()[:_NAME_LIMIT]
    if not cleaned.lower().endswith(".docx"):
        stem = cleaned or "vanban"
        cleaned = f"{stem}.docx"
    return cleaned or "vanban.docx"


def storage_dir() -> Path:
    raw = os.environ.get("EDITOR_STORAGE_DIR", "").strip()
    if raw:
        return Path(raw)
    return Path(tempfile.gettempdir()) / "vanban-editor"


_store: EditorStore | None = None
_store_root: str | None = None


def get_store() -> EditorStore:
    global _store, _store_root
    root = str(storage_dir())
    if _store is None or _store_root != root:
        _store = EditorStore(Path(root))
        _store_root = root
    return _store

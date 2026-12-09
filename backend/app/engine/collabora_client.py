"""Collabora convert-to for the legacy endpoint. HTTP stays in app.collabora."""

from __future__ import annotations

import re
import threading
import time
from io import BytesIO

import httpx
from docx import Document

from app import collabora
from app.collabora import CollaboraError
from app.engine import legacy_config

_TARGETS = {"docx", "pdf", "doc"}
_EXT = re.compile(r"^\.[A-Za-z0-9]{1,8}$")
_gate_lock = threading.Lock()
_gate: threading.BoundedSemaphore | None = None
_gate_limit: int | None = None


class CollaboraClientError(Exception):
    """Conversion failed. The message has no document text."""


def health_check(timeout: float | None = None) -> None:
    """Confirm Collabora answers before a conversion."""
    config = legacy_config.load_legacy_config()
    seconds = config.collabora_timeout_seconds if timeout is None else timeout
    http_timeout = httpx.Timeout(seconds, connect=config.collabora_connect_seconds)
    try:
        collabora.probe_collabora(config.collabora_url, http_timeout)
    except CollaboraError as exc:
        raise CollaboraClientError(_message(exc)) from exc


def convert(file_bytes: bytes, src_ext: str, target_format: str, timeout: float) -> bytes:
    """POST convert-to through convert_office. Retry 5xx and timeouts only."""
    if target_format not in _TARGETS:
        raise CollaboraClientError("Collabora từ chối định dạng đích.")
    if not _EXT.fullmatch(src_ext):
        raise CollaboraClientError("Đuôi file không được hỗ trợ.")
    config = legacy_config.load_legacy_config()
    if not file_bytes:
        raise CollaboraClientError("File tải lên đang trống.")
    if len(file_bytes) > config.max_upload_bytes:
        mib = config.max_upload_bytes // (1024 * 1024)
        raise CollaboraClientError(f"File vượt quá giới hạn {mib} MB.")
    http_timeout = httpx.Timeout(timeout, connect=config.collabora_connect_seconds)
    with _semaphore(config.max_concurrency):
        health_check(timeout)
        attempts = config.collabora_retries + 1
        data: bytes | None = None
        for attempt in range(attempts):
            try:
                data = collabora.convert_office(
                    file_bytes,
                    target_format,
                    f"upload{src_ext}",
                    timeout=http_timeout,
                    base_url=config.collabora_url,
                )
                break
            except CollaboraError as exc:
                if not _retryable(exc) or attempt + 1 >= attempts:
                    raise CollaboraClientError(_message(exc)) from exc
                delay = config.collabora_backoff_seconds * (2**attempt)
                if delay > 0:
                    time.sleep(delay)
        if data is None:
            raise CollaboraClientError("Không chuyển được file qua Collabora.")
        if target_format == "docx":
            try:
                Document(BytesIO(data))
            except Exception as exc:
                raise CollaboraClientError("File .docx trả về không đọc được.") from exc
        return data


def _retryable(exc: CollaboraError) -> bool:
    if exc.reason == "timeout":
        return True
    return exc.reason == "status" and exc.status_code is not None and 500 <= exc.status_code <= 599


def _message(exc: CollaboraError) -> str:
    if exc.reason == "unconfigured":
        return "Chưa cấu hình Collabora."
    if exc.reason == "timeout":
        return "Hết thời gian chờ Collabora."
    if exc.reason == "status" and exc.status_code is not None and 400 <= exc.status_code < 500:
        return "Collabora từ chối file."
    if exc.reason in {"not-docx", "not-pdf", "not-doc"}:
        return "File Collabora trả về không đúng định dạng."
    return "Không chuyển được file qua Collabora."


def _semaphore(limit: int) -> threading.BoundedSemaphore:
    global _gate, _gate_limit
    with _gate_lock:
        if _gate is None or _gate_limit != limit:
            _gate = threading.BoundedSemaphore(limit)
            _gate_limit = limit
        return _gate

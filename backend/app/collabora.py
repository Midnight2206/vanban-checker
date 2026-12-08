"""Talk to a Collabora CODE container on the private network. No other document service."""

from __future__ import annotations

import os

import httpx

from app.engine.format_report import PdfCheck
from app.limits import MAX_UPLOAD_BYTES, PDF_CHECK_MAX_BYTES

PDF_SKIPPED_WARNING = "Chưa kiểm tra PDF."
_CONNECT_SECONDS = 2.0
_READ_SECONDS = 45.0


class CollaboraError(Exception):
    """Conversion failed or Collabora is unreachable. Carries no document text."""


def collabora_base_url() -> str:
    return os.environ.get("COLLABORA_URL", "").strip().rstrip("/")


def _timeout() -> httpx.Timeout:
    return httpx.Timeout(_READ_SECONDS, connect=_CONNECT_SECONDS)


def _post(url: str, files: dict, timeout: httpx.Timeout) -> httpx.Response:
    return httpx.post(url, files=files, timeout=timeout, follow_redirects=False)


def convert_office(content: bytes, target: str, filename: str) -> bytes:
    """POST /cool/convert-to/{target}. Raises CollaboraError without the response body."""
    if target not in {"docx", "pdf"}:
        raise CollaboraError("target")
    base = collabora_base_url()
    if not base:
        raise CollaboraError("unconfigured")
    url = f"{base}/cool/convert-to/{target}"
    try:
        response = _post(
            url,
            files={"data": (filename, content, "application/octet-stream")},
            timeout=_timeout(),
        )
    except httpx.HTTPError as exc:
        raise CollaboraError("network") from exc
    if response.status_code != 200:
        raise CollaboraError("status")
    data = response.content
    ceiling = MAX_UPLOAD_BYTES if target == "docx" else PDF_CHECK_MAX_BYTES
    if len(data) > ceiling:
        raise CollaboraError("size")
    if target == "docx" and not data.startswith(b"PK"):
        raise CollaboraError("not-docx")
    if target == "pdf" and not data.startswith(b"%PDF"):
        raise CollaboraError("not-pdf")
    return data


def check_pdf(docx: bytes) -> PdfCheck:
    """docx → PDF for /api/normalize. Unconfigured stays quiet. Failures skip with a warning."""
    if not collabora_base_url():
        return PdfCheck(status="skipped", warning=None)
    try:
        convert_office(docx, "pdf", "vanban.docx")
    except CollaboraError:
        return PdfCheck(status="skipped", warning=PDF_SKIPPED_WARNING)
    return PdfCheck(status="ok", warning=None)

"""Accept .doc and .docx. .doc becomes .docx through the local Collabora container."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException

from app.collabora import CollaboraError, convert_office
from app.limits import MAX_UPLOAD_BYTES

_FORMAT_ERROR = "Chỉ hỗ trợ file định dạng .doc hoặc .docx."
DOC_PENDING_WARNING = "Chưa chuyển được file .doc."


@dataclass(frozen=True)
class PreparedUpload:
    content: bytes
    name: str
    warning: str | None = None


def prepare_office_bytes(filename: str | None, content: bytes) -> PreparedUpload:
    """Return docx bytes, or the original .doc when Collabora cannot convert it yet."""
    name = Path(filename or "").name
    lower = name.lower()
    if lower.endswith(".docx"):
        _reject_empty_or_huge(content)
        return PreparedUpload(content, name or "vanban.docx")
    if lower.endswith(".doc"):
        _reject_empty_or_huge(content)
        try:
            converted = convert_office(content, "docx", name or "vanban.doc")
        except CollaboraError:
            return PreparedUpload(content, name or "vanban.doc", warning=DOC_PENDING_WARNING)
        stem = (name or "vanban.doc")[: -len(".doc")] or "vanban"
        return PreparedUpload(converted, f"{stem}.docx")
    raise HTTPException(status_code=400, detail=_FORMAT_ERROR)


def _reject_empty_or_huge(content: bytes) -> None:
    if not content:
        raise HTTPException(status_code=400, detail="File tải lên đang trống.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File vượt quá giới hạn 15 MB.")

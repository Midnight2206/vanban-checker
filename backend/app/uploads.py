"""Accept .doc and .docx. .doc becomes .docx through the local Collabora container."""

from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException

from app.collabora import CollaboraError, convert_office
from app.limits import MAX_UPLOAD_BYTES

_FORMAT_ERROR = "Chỉ hỗ trợ file định dạng .doc hoặc .docx."
_DOC_ERROR = "Không chuyển được file .doc."


def prepare_office_bytes(filename: str | None, content: bytes) -> tuple[bytes, str]:
    """Return docx bytes and a .docx file name. .docx bytes are not sent anywhere."""
    name = Path(filename or "").name
    lower = name.lower()
    if lower.endswith(".docx"):
        _reject_empty_or_huge(content)
        return content, name or "vanban.docx"
    if lower.endswith(".doc"):
        _reject_empty_or_huge(content)
        try:
            converted = convert_office(content, "docx", name)
        except CollaboraError:
            raise HTTPException(status_code=503, detail=_DOC_ERROR) from None
        stem = name[: -len(".doc")] or "vanban"
        return converted, f"{stem}.docx"
    raise HTTPException(status_code=400, detail=_FORMAT_ERROR)


def _reject_empty_or_huge(content: bytes) -> None:
    if not content:
        raise HTTPException(status_code=400, detail="File tải lên đang trống.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File vượt quá giới hạn 15 MB.")

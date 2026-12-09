"""WOPI CheckFileInfo, GetFile, PutFile, plus the session the browser opens."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from urllib.parse import quote, urlencode

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response

from app.editor.store import get_store
from app.editor.tokens import file_id_from_token, issue_token, token_ttl, wopi_secret
from app.limits import MAX_UPLOAD_BYTES
from app.uploads import prepare_office_bytes

router = APIRouter()

_UNAUTHORIZED = "Không có quyền mở tệp."
_EXPIRED = "Tệp đã hết hạn."
_SETUP = "Chưa cấu hình máy soạn thảo."


def _max_age() -> float:
    return float(token_ttl() + 300)


def _bearer(request: Request) -> str:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return ""


def _presented_token(request: Request, access_token: str | None) -> str:
    return (access_token or "").strip() or _bearer(request)


def _authorized_id(request: Request, file_id: str, access_token: str | None) -> str:
    secret = wopi_secret()
    if not secret:
        raise HTTPException(status_code=503, detail=_SETUP)
    bound = file_id_from_token(_presented_token(request, access_token), secret)
    if bound is None or bound != file_id:
        raise HTTPException(status_code=401, detail=_UNAUTHORIZED)
    return file_id


def _editor_origin(request: Request) -> str:
    allowed = {
        item.strip()
        for item in os.environ.get(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if item.strip()
    }
    origin = request.headers.get("origin", "").strip()
    if origin in allowed:
        return origin
    configured = os.environ.get("EDITOR_PUBLIC_ORIGIN", "").strip()
    if configured:
        return configured
    return next(iter(allowed), "")


def _wopi_src(file_id: str) -> str:
    base = os.environ.get("WOPI_SRC_BASE", "").strip().rstrip("/")
    if not base:
        raise HTTPException(status_code=503, detail=_SETUP)
    return f"{base}/wopi/files/{file_id}"


@router.post("/api/editor/session")
async def editor_session(request: Request, file: UploadFile = File(...)):
    """Store one upload and return a same-origin Collabora URL. Token expires quickly."""
    secret = wopi_secret()
    if not secret or not os.environ.get("WOPI_SRC_BASE", "").strip():
        raise HTTPException(status_code=503, detail=_SETUP)
    content = await file.read()
    prepared = prepare_office_bytes(file.filename, content)
    if prepared.warning is not None:
        return {"converted": False, "warning": prepared.warning, "filename": prepared.name}
    docx, name = prepared.content, prepared.name
    store = get_store()
    store.cleanup(_max_age())
    stored = store.create(name, docx, max_age=_max_age(), origin=_editor_origin(request))
    token, expires_at = issue_token(stored.file_id, secret)
    query = urlencode(
        {
            "WOPISrc": _wopi_src(stored.file_id),
            "access_token": token,
            "lang": "vi",
        }
    )
    return {
        "file_id": stored.file_id,
        "access_token": token,
        "expires_at": expires_at,
        "iframe_path": f"/browser/dist/cool.html?{query}",
        "file_name": stored.name,
    }


@router.get("/api/editor/files/{file_id}")
def download_edited(
    file_id: str,
    request: Request,
    access_token: str | None = Query(default=None),
):
    _authorized_id(request, file_id, access_token)
    found = get_store().read(file_id)
    if found is None:
        raise HTTPException(status_code=404, detail=_EXPIRED)
    stored, content = found
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(stored.name)}"},
    )


@router.get("/wopi/files/{file_id}")
def check_file_info(
    file_id: str,
    request: Request,
    access_token: str | None = Query(default=None),
):
    _authorized_id(request, file_id, access_token)
    found = get_store().read(file_id)
    if found is None:
        raise HTTPException(status_code=404, detail=_EXPIRED)
    stored, content = found
    origin = stored.origin or _editor_origin(request)
    return {
        "BaseFileName": stored.name,
        "Size": len(content),
        "OwnerId": "local",
        "UserId": "local",
        "UserFriendlyName": "Người soạn",
        "Version": stored.version,
        "UserCanWrite": True,
        "ReadOnly": False,
        "SupportsUpdate": True,
        "SupportsLocks": False,
        "UserCanNotWriteRelative": True,
        "PostMessageOrigin": origin,
        "HidePrintOption": True,
        "DisablePrint": True,
        "DisableExport": True,
        "EnableOwnerTermination": True,
        "IsAnonymousUser": True,
    }


@router.get("/wopi/files/{file_id}/contents")
def get_file(
    file_id: str,
    request: Request,
    access_token: str | None = Query(default=None),
):
    _authorized_id(request, file_id, access_token)
    found = get_store().read(file_id)
    if found is None:
        raise HTTPException(status_code=404, detail=_EXPIRED)
    stored, content = found
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"X-WOPI-ItemVersion": stored.version},
    )


@router.post("/wopi/files/{file_id}/contents")
async def put_file(
    file_id: str,
    request: Request,
    access_token: str | None = Query(default=None),
):
    """PutFile. A lock override is refused; CODE is told this host does not lock."""
    _authorized_id(request, file_id, access_token)
    override = request.headers.get("x-wopi-override", "PUT").strip().upper()
    if override not in {"", "PUT"}:
        raise HTTPException(status_code=501, detail="Không hỗ trợ thao tác này.")
    content = await request.body()
    if not content:
        raise HTTPException(status_code=400, detail="File tải lên đang trống.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File vượt quá giới hạn 15 MB.")
    try:
        stored = get_store().overwrite(file_id, content)
    except ValueError:
        raise HTTPException(status_code=413, detail="File vượt quá giới hạn 15 MB.") from None
    if stored is None:
        raise HTTPException(status_code=404, detail=_EXPIRED)
    stamp = datetime.fromtimestamp(stored.updated_at, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.0000000Z")
    return Response(
        content=b"",
        status_code=200,
        headers={"X-WOPI-ItemVersion": stored.version, "Last-Modified": stamp},
    )

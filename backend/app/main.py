from __future__ import annotations

import os
import subprocess
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.engine.analyzer import analyze_docx_bytes
from app.engine.fixer import fix_docx_bytes
from app.engine.office_preview import OfficePreviewError, render_docx
from app.standards import get_standard, list_standards

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
_DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"


def cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", _DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


app = FastAPI(title="Văn bản Checker API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _validate_docx(file: UploadFile, content: bytes) -> None:
    name = (file.filename or "").lower()
    if not name.endswith(".docx"):
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ file định dạng .docx.")
    if not content:
        raise HTTPException(status_code=400, detail="File tải lên đang trống.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File vượt quá giới hạn 15 MB.")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/standards")
def api_standards():
    return {
        "standards": [
            {
                "id": s.id,
                "name": s.name,
                "short_name": s.short_name,
                "reference": s.reference,
                "description": s.description,
            }
            for s in list_standards()
        ]
    }


@app.post("/api/analyze")
async def api_analyze(
    file: UploadFile = File(...),
    standard_id: str = Form("nd30_2020"),
):
    """Phân tích thể thức. Issue thêm paragraph_index, section_index, start, end (có thể null). Kết quả thêm page_count, pages, sections, pagination từ ngắt trang Word đã lưu."""
    content = await file.read()
    _validate_docx(file, content)
    try:
        standard = get_standard(standard_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    try:
        result = analyze_docx_bytes(content, file.filename or "document.docx", standard)
    except Exception:
        raise HTTPException(status_code=400, detail="Không đọc được file .docx. Vui lòng kiểm tra file có bị hỏng không.")
    return result


@app.post("/api/preview")
async def api_preview(file: UploadFile = File(...)):
    """LibreOffice đọc file và trả từng trang đúng khổ, đúng ngắt trang."""
    content = await file.read()
    _validate_docx(file, content)
    try:
        pages = await run_in_threadpool(render_docx, content)
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=400, detail="Đọc file quá thời gian.")
    except OfficePreviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"pages": pages}


@app.post("/api/fix")
async def api_fix(
    file: UploadFile = File(...),
    standard_id: str = Form("nd30_2020"),
    rules: str = Form(""),
):
    content = await file.read()
    _validate_docx(file, content)
    try:
        standard = get_standard(standard_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    selected_rules = {r.strip() for r in rules.split(",") if r.strip()} if rules else None
    try:
        fixed_bytes = fix_docx_bytes(content, standard, selected_rules)
    except Exception:
        raise HTTPException(status_code=400, detail="Không xử lý được file .docx.")

    base_name = (file.filename or "vanban.docx").rsplit(".", 1)[0]
    out_name = f"{base_name}_da_chuan_hoa.docx"
    return Response(
        content=fixed_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(out_name)}",
        },
    )

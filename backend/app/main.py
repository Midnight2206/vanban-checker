from __future__ import annotations

import base64
import os
from io import BytesIO
from urllib.parse import quote

from docx import Document
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.engine.analyzer import analyze_docx_bytes
from app.engine.fixer import fix_docx_bytes
from app.engine.spelling_check import check_docx_bytes
from app.engine.format_config import load_format_config
from app.engine.format_report import ExtractedHeader, FormatReport, PdfCheck
from app.engine.normalize_paragraphs import normalize_paragraphs
from app.engine.rebuild_header_block import rebuild_header_block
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


@app.post("/api/normalize")
async def api_normalize(
    file: UploadFile = File(...),
    standard_id: str = Form("nd30_2020"),
    rebuild_header: bool = Form(False),
    dry_run: bool = Form(False),
):
    """Chuẩn hóa đoạn trên bản sao. Không nhận mm hay cỡ chữ từ client."""
    content = await file.read()
    _validate_docx(file, content)
    try:
        standard = get_standard(standard_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        document = Document(BytesIO(content))
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Không đọc được file .docx. Vui lòng kiểm tra file có bị hỏng không.",
        ) from None
    try:
        return _normalize_copy(document, standard, rebuild_header=rebuild_header, dry_run=dry_run)
    except Exception:
        raise HTTPException(status_code=400, detail="Không xử lý được file .docx.") from None


@app.post("/api/spelling")
async def api_spelling(file: UploadFile = File(...)):
    """Cảnh báo chính tả từ catalog trong repo. Không sửa chữ."""
    content = await file.read()
    _validate_docx(file, content)
    try:
        return check_docx_bytes(content)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Không đọc được file .docx. Vui lòng kiểm tra file có bị hỏng không.",
        ) from None


def _normalize_copy(document, standard, *, rebuild_header: bool, dry_run: bool) -> FormatReport:
    config = load_format_config(standard, rebuild_header=rebuild_header)
    applied = []
    warnings: list[str] = []
    confidence = None
    header_rebuilt = False
    extracted = ExtractedHeader()
    if rebuild_header:
        rebuilt = rebuild_header_block(document, config)
        applied.extend(rebuilt.changes)
        if rebuilt.warning:
            warnings.append(rebuilt.warning)
        confidence = rebuilt.confidence
        header_rebuilt = rebuilt.rebuilt
        extracted = rebuilt.extracted
    paragraph_changes = normalize_paragraphs(document, config)
    applied.extend(paragraph_changes)
    if any(change.kind == "tab_kept" for change in paragraph_changes):
        warnings.append("cần kiểm tra thủ công")
    docx_base64 = None
    if not dry_run:
        out = BytesIO()
        document.save(out)
        docx_base64 = base64.b64encode(out.getvalue()).decode("ascii")
    # PDF conversion is paused. Keep the step visible, but do not warn on every run.
    return FormatReport(
        dry_run=dry_run,
        standard_id=standard.id,
        applied=applied,
        warnings=warnings,
        confidence=confidence,
        header_rebuilt=header_rebuilt,
        extracted=extracted,
        pdf_check=PdfCheck(status="skipped", warning=None),
        docx_base64=docx_base64,
    )

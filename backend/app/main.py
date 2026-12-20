from __future__ import annotations

import base64
import os
from io import BytesIO
from urllib.parse import quote

from docx import Document
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.collabora import check_pdf
from app.editor.routes import router as editor_router
from app.engine.analyzer import analyze_docx_bytes
from app.engine.collabora_client import CollaboraClientError, convert as convert_with_collabora
from app.engine.docx_walker import convert_legacy_docx
from app.engine.fixer import fix_docx_bytes
from app.engine import legacy_config
from app.engine.spelling_check import check_docx_bytes
from app.engine.format_config import load_format_config
from app.engine.format_report import ExtractedHeader, FormatReport, PdfCheck
from app.engine.insert_header_lines import insert_missing_header_lines
from app.engine.normalize_paragraphs import normalize_paragraphs
from app.engine.rebuild_header_block import rebuild_header_block
from app.limits import MAX_UPLOAD_BYTES
from app.redact import install_log_redaction
from app.standards import get_standard, list_standards
from app.uploads import PreparedUpload, prepare_office_bytes

_DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"
install_log_redaction()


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
app.include_router(editor_router)


async def _read_office(file: UploadFile) -> PreparedUpload:
    content = await file.read()
    return prepare_office_bytes(file.filename, content)


def _pending_doc(prepared: PreparedUpload) -> dict | None:
    if prepared.warning is None:
        return None
    return {"converted": False, "warning": prepared.warning, "filename": prepared.name}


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


@app.post("/api/convert")
async def api_convert(file: UploadFile = File(...)):
    """Turn .doc into .docx via Collabora. A .docx is returned unchanged."""
    prepared = await _read_office(file)
    pending = _pending_doc(prepared)
    if pending is not None:
        return pending
    content, name = prepared.content, prepared.name
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}",
        },
    )


@app.post("/api/analyze")
async def api_analyze(
    file: UploadFile = File(...),
    standard_id: str = Form("nd30_2020"),
):
    """Phân tích thể thức. Issue thêm paragraph_index, section_index, start, end (có thể null). Kết quả thêm page_count, pages, sections, pagination từ ngắt trang Word đã lưu."""
    prepared = await _read_office(file)
    pending = _pending_doc(prepared)
    if pending is not None:
        return pending
    content, name = prepared.content, prepared.name
    try:
        standard = get_standard(standard_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    try:
        result = analyze_docx_bytes(content, name, standard)
    except Exception:
        raise HTTPException(status_code=400, detail="Không đọc được file .docx. Vui lòng kiểm tra file có bị hỏng không.")
    return result


@app.post("/api/fix")
async def api_fix(
    file: UploadFile = File(...),
    standard_id: str = Form("nd30_2020"),
    rules: str = Form(""),
):
    prepared = await _read_office(file)
    pending = _pending_doc(prepared)
    if pending is not None:
        return pending
    content, name = prepared.content, prepared.name
    try:
        standard = get_standard(standard_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    selected_rules = {r.strip() for r in rules.split(",") if r.strip()} if rules else None
    try:
        fixed_bytes = fix_docx_bytes(content, standard, selected_rules)
    except Exception:
        raise HTTPException(status_code=400, detail="Không xử lý được file .docx.")

    base_name = name.rsplit(".", 1)[0]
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
    prepared = await _read_office(file)
    pending = _pending_doc(prepared)
    if pending is not None:
        return pending
    content = prepared.content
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


def _validate_docx(file: UploadFile, content: bytes) -> None:
    name = (file.filename or "").lower()
    if not name.endswith(".docx"):
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ file định dạng .docx.")
    if not content:
        raise HTTPException(status_code=400, detail="File tải lên đang trống.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File vượt quá giới hạn 15 MB.")


@app.post("/api/legacy-convert")
def api_legacy_convert(
    file: UploadFile = File(...),
    dry_run: bool = Form(False),
):
    """Convert TCVN3/VNI on a copy. Off unless config enables it. Does not normalize paragraphs."""
    config = legacy_config.load_legacy_config()
    if not config.enabled:
        raise HTTPException(status_code=404, detail="Chức năng chuyển mã cũ đang tắt.")
    content = file.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="File tải lên đang trống.")
    if len(content) > config.max_upload_bytes:
        mib = config.max_upload_bytes // (1024 * 1024)
        raise HTTPException(status_code=413, detail=f"File vượt quá giới hạn {mib} MB.")
    name = (file.filename or "").lower()
    try:
        if name.endswith(".docx"):
            office = content
        elif name.endswith(".doc"):
            office = convert_with_collabora(
                content,
                ".doc",
                "docx",
                config.collabora_timeout_seconds,
            )
        else:
            raise HTTPException(status_code=400, detail="Chỉ hỗ trợ file định dạng .doc hoặc .docx.")
        result = convert_legacy_docx(office, dry_run=dry_run, config=config)
    except CollaboraClientError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Không đọc được file .docx.") from None
    body = result.report.model_dump()
    if not dry_run and result.docx_bytes is not None:
        body["docx_base64"] = base64.b64encode(result.docx_bytes).decode("ascii")
    return body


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
    applied.extend(insert_missing_header_lines(document, standard))
    paragraph_changes = normalize_paragraphs(document, config)
    applied.extend(paragraph_changes)
    if any(change.kind == "tab_kept" for change in paragraph_changes):
        warnings.append("cần kiểm tra thủ công")
    docx_base64 = None
    if dry_run:
        pdf_check = PdfCheck(status="skipped", warning=None)
    else:
        out = BytesIO()
        document.save(out)
        raw = out.getvalue()
        docx_base64 = base64.b64encode(raw).decode("ascii")
        pdf_check = check_pdf(raw)
    return FormatReport(
        dry_run=dry_run,
        standard_id=standard.id,
        applied=applied,
        warnings=warnings,
        confidence=confidence,
        header_rebuilt=header_rebuilt,
        extracted=extracted,
        pdf_check=pdf_check,
        docx_base64=docx_base64,
    )

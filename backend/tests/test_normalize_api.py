from __future__ import annotations

import base64
from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient

from app.main import MAX_UPLOAD_BYTES, app

_BODY = "Cơ quan hoàn thành báo cáo quý này theo đúng tiến độ được giao."
_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_PDF_WARNING = "Chưa kiểm tra PDF."


def _bytes_of(build) -> bytes:
    doc = Document()
    build(doc)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _post(data: bytes, filename: str = "mau.docx", form: dict | None = None):
    client = TestClient(app)
    return client.post(
        "/api/normalize",
        files={"file": (filename, data, _DOCX)},
        data=form or {},
    )


def _plain() -> bytes:
    return _bytes_of(lambda doc: doc.add_paragraph(_BODY))


def _with_mid_tab() -> bytes:
    return _bytes_of(
        lambda doc: (
            doc.add_paragraph(_BODY),
            doc.add_paragraph("Người ký\tTrần An"),
        )
    )


def _with_leading_tab() -> bytes:
    return _bytes_of(lambda doc: doc.add_paragraph(f"\t{_BODY}"))


def _four_lines() -> bytes:
    def build(doc):
        supervising = doc.add_paragraph("BỘ NỘI VỤ")
        supervising.runs[0].bold = False
        unit = doc.add_paragraph("CỤC KẾ HOẠCH")
        unit.runs[0].bold = True
        doc.add_paragraph("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM")
        doc.add_paragraph("Độc lập - Tự do - Hạnh phúc")

    return _bytes_of(build)


def test_dry_run_has_no_docx():
    response = _post(_with_leading_tab(), form={"dry_run": "true"})

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is True
    assert isinstance(body["applied"], list)
    assert body["applied"]
    assert body["docx_base64"] is None
    assert body["pdf_check"] == {"status": "skipped", "warning": None}
    assert _PDF_WARNING not in body["warnings"]


def test_saved_run_returns_docx_and_skips_pdf_without_a_warning():
    response = _post(_plain())

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is False
    assert body["docx_base64"]
    assert base64.b64decode(body["docx_base64"])[:2] == b"PK"
    assert body["pdf_check"] == {"status": "skipped", "warning": None}
    assert _PDF_WARNING not in body["warnings"]
    assert body["confidence"] is None
    assert body["header_rebuilt"] is False


def test_rebuild_off_leaves_header():
    response = _post(_four_lines(), form={"rebuild_header": "false"})

    assert response.status_code == 200
    body = response.json()
    assert body["confidence"] is None
    assert body["header_rebuilt"] is False
    assert "Giữ nguyên khối quốc hiệu." not in body["warnings"]
    saved = Document(BytesIO(base64.b64decode(body["docx_base64"])))
    assert len(saved.tables) == 0


def test_rebuild_on_dry_run_reports_the_block_without_docx():
    response = _post(_four_lines(), form={"rebuild_header": "true", "dry_run": "true"})

    assert response.status_code == 200
    body = response.json()
    assert body["docx_base64"] is None
    assert body["header_rebuilt"] is True
    assert body["confidence"] == 1
    assert any(change["kind"] == "header_block" for change in body["applied"])
    assert body["extracted"]["supervising_agency"] == "BỘ NỘI VỤ"
    assert body["extracted"]["unit_name"] == "CỤC KẾ HOẠCH"
    assert body["pdf_check"]["warning"] is None
    assert _PDF_WARNING not in body["warnings"]


def test_fix_endpoint_still_returns_docx():
    client = TestClient(app)
    response = client.post(
        "/api/fix",
        files={"file": ("mau.docx", _plain(), _DOCX)},
        data={"standard_id": "nd30_2020"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(_DOCX)
    assert response.content[:2] == b"PK"


def test_analyze_contract_unchanged():
    client = TestClient(app)
    response = client.post(
        "/api/analyze",
        files={"file": ("mau.docx", _plain(), _DOCX)},
        data={"standard_id": "nd30_2020"},
    )

    assert response.status_code == 200
    body = response.json()
    assert "issues" in body
    assert "docx_base64" not in body
    assert "confidence" not in body


def test_tab_warning_copy():
    response = _post(_with_mid_tab())

    assert response.status_code == 200
    warnings = response.json()["warnings"]
    assert warnings.count("cần kiểm tra thủ công") == 1


def test_words_survive_normalize():
    response = _post(_with_leading_tab(), form={"dry_run": "false"})

    assert response.status_code == 200
    saved = Document(BytesIO(base64.b64decode(response.json()["docx_base64"])))
    assert any(paragraph.text == _BODY for paragraph in saved.paragraphs)


def test_reuses_existing_upload_errors():
    empty = _post(b"", filename="trong.docx")
    assert empty.status_code == 400
    assert empty.json()["detail"] == "File tải lên đang trống."

    wrong = _post(b"xin chao", filename="ghi-chu.txt")
    assert wrong.status_code == 400
    assert wrong.json()["detail"] == "Chỉ hỗ trợ file định dạng .doc hoặc .docx."

    unknown = _post(_plain(), form={"standard_id": "khong-co"})
    assert unknown.status_code == 400
    assert unknown.json()["detail"] == "Không tìm thấy bộ quy chuẩn: khong-co"

    broken = _post(b"not-a-docx", filename="hong.docx")
    assert broken.status_code == 400
    assert broken.json()["detail"] == "Không đọc được file .docx. Vui lòng kiểm tra file có bị hỏng không."

    huge = _post(b"x" * (MAX_UPLOAD_BYTES + 1), filename="lon.docx")
    assert huge.status_code == 413
    assert huge.json()["detail"] == "File vượt quá giới hạn 15 MB."

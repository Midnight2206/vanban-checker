"""POST /api/spelling is additive. Analyze, fix, and normalize stay on their old contract."""

from __future__ import annotations

from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient

from app.main import app

_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _docx(text: str) -> bytes:
    document = Document()
    document.add_paragraph(text)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_spelling_endpoint_warns_and_does_not_return_a_docx():
    client = TestClient(app)
    response = client.post(
        "/api/spelling",
        files={"file": ("mau.docx", _docx("Thành phố Thái Nguyên"), _DOCX)},
    )

    assert response.status_code == 200
    body = response.json()
    assert "docx_base64" not in body
    assert body["manual_checks"] == []
    assert body["warnings"][0]["entry_id"] == "place.admin-unit.generic-lowercase"
    assert body["warnings"][0]["quoted_form"] == "thành phố Thái Nguyên"
    assert body["warnings"][0]["paragraph_index"] == 1


def test_spelling_endpoint_rejects_a_non_docx():
    client = TestClient(app)
    response = client.post(
        "/api/spelling",
        files={"file": ("mau.txt", b"Thanh pho", "text/plain")},
    )

    assert response.status_code == 400


def test_analyze_fix_and_normalize_ignore_the_spelling_catalog():
    client = TestClient(app)
    payload = _docx("Thành phố Thái Nguyên")
    files = {"file": ("mau.docx", payload, _DOCX)}

    analyzed = client.post("/api/analyze", files=files, data={"standard_id": "nd30_2020"})
    assert analyzed.status_code == 200
    assert "place.admin-unit" not in analyzed.text
    assert "manual_checks" not in analyzed.json()
    assert "quoted_form" not in analyzed.text

    fixed = client.post("/api/fix", files=files, data={"standard_id": "nd30_2020"})
    assert fixed.status_code == 200
    assert fixed.content[:2] == b"PK"

    normalized = client.post("/api/normalize", files=files, data={"standard_id": "nd30_2020"})
    assert normalized.status_code == 200
    assert "place.admin-unit" not in normalized.text
    assert normalized.json()["warnings"] == []

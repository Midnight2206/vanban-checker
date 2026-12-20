"""POST /api/spelling stays read-only. Analyze lists confident hits; fix and normalize do not rewrite them."""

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


def test_analyze_lists_a_confident_spelling_hit_without_new_response_keys():
    """Upload checks the catalog. The issue list gains a warning; the JSON shape does not."""
    client = TestClient(app)
    text = "Cuộc họp tổ chức tại Thành phố Thái Nguyên vào sáng nay theo lịch đã thống nhất."
    payload = _docx(text)
    files = {"file": ("mau.docx", payload, _DOCX)}

    analyzed = client.post("/api/analyze", files=files, data={"standard_id": "nd30_2020"})
    assert analyzed.status_code == 200
    body = analyzed.json()
    assert "manual_checks" not in body
    assert "quoted_form" not in analyzed.text
    assert "place.admin-unit" not in analyzed.text
    hits = [item for item in body["issues"] if item["rule_id"] == "spelling"]
    assert len(hits) == 1
    hit = hits[0]
    assert hit["severity"] == "warning"
    assert hit["auto_fixable"] is False
    assert hit["paragraph_index"] == 1
    assert hit["location"] == "Đoạn 1"
    assert hit["start"] == text.index("Thành phố Thái Nguyên")
    assert text[hit["start"] : hit["end"]] == hit["current_value"] == "Thành phố Thái Nguyên"
    assert hit["expected_value"] == "thành phố Thái Nguyên"
    assert text not in hit["message"]
    assert body["summary"]["warnings"] == sum(1 for item in body["issues"] if item["severity"] == "warning")

    fixed = client.post("/api/fix", files=files, data={"standard_id": "nd30_2020"})
    assert fixed.status_code == 200
    assert fixed.content[:2] == b"PK"
    fixed_doc = Document(BytesIO(fixed.content))
    assert any(paragraph.text == text for paragraph in fixed_doc.paragraphs)

    normalized = client.post("/api/normalize", files=files, data={"standard_id": "nd30_2020"})
    assert normalized.status_code == 200
    assert "place.admin-unit" not in normalized.text
    assert "Thành phố Thái Nguyên" not in normalized.text
    assert normalized.json()["warnings"] == []


def test_uncertain_catalog_item_stays_manual_and_out_of_the_issue_list():
    client = TestClient(app)
    text = "Xong chữ , chữ và vẫn còn đủ dài để là một đoạn thân của văn bản này."
    payload = _docx(text)
    files = {"file": ("mau.docx", payload, _DOCX)}

    analyzed = client.post("/api/analyze", files=files, data={"standard_id": "nd30_2020"})
    assert analyzed.status_code == 200
    assert [item for item in analyzed.json()["issues"] if item["rule_id"] == "spelling"] == []

    spelling = client.post("/api/spelling", files=files)
    assert spelling.status_code == 200
    assert spelling.json()["warnings"] == []
    assert spelling.json()["manual_checks"] == []

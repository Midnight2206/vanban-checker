"""POST /api/legacy-convert is off until config enables it."""

from __future__ import annotations

import base64
from dataclasses import replace
from io import BytesIO

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from fastapi.testclient import TestClient

from app.engine.legacy_config import load_legacy_config
from app.limits import MAX_UPLOAD_BYTES
from app.main import app

_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
SAMPLE = "Céng hßa x· héi chñ nghÜa ViÖt Nam"
EXPECTED = "Cộng hòa xã hội chủ nghĩa Việt Nam"


def _docx(text: str = SAMPLE, font: str = ".VnTime") -> bytes:
    document = Document()
    run = document.add_paragraph().add_run(text)
    r_pr = run._element.get_or_add_rPr()
    fonts = OxmlElement("w:rFonts")
    for slot in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(slot), font)
    r_pr.append(fonts)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _enable(monkeypatch, **overrides):
    config = replace(load_legacy_config(), enabled=True, **overrides)
    monkeypatch.setattr("app.engine.legacy_config.load_legacy_config", lambda: config)


def test_endpoint_is_off_by_default_and_existing_routes_do_not_convert(monkeypatch):
    def boom(*_args, **_kwargs):
        raise AssertionError("legacy convert")

    monkeypatch.setattr("app.main.convert_legacy_docx", boom)
    client = TestClient(app)
    payload = _docx()
    refused = client.post(
        "/api/legacy-convert",
        files={"file": ("mau.docx", payload, _DOCX)},
    )
    assert refused.status_code == 404
    for path in ("/api/analyze", "/api/fix", "/api/normalize"):
        response = client.post(path, files={"file": ("mau.docx", payload, _DOCX)})
        assert response.status_code == 200, path


def test_dry_run_returns_the_report_without_a_file(monkeypatch):
    _enable(monkeypatch)
    response = TestClient(app).post(
        "/api/legacy-convert",
        files={"file": ("mau.docx", _docx(), _DOCX)},
        data={"dry_run": "true"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "docx_base64" not in body
    assert body["converted_runs"]["tcvn3"] == 1
    assert body["converted_chars"] > 0
    assert SAMPLE not in response.text
    assert EXPECTED not in response.text


def test_enabled_docx_returns_unicode_and_does_not_call_collabora(monkeypatch):
    _enable(monkeypatch)

    def boom(*_args, **_kwargs):
        raise AssertionError("collabora")

    monkeypatch.setattr("app.main.convert_with_collabora", boom)
    response = TestClient(app).post(
        "/api/legacy-convert",
        files={"file": ("mau.docx", _docx(), _DOCX)},
    )
    assert response.status_code == 200
    body = response.json()
    opened = Document(BytesIO(base64.b64decode(body["docx_base64"])))
    assert opened.paragraphs[0].text == EXPECTED
    fonts = opened.paragraphs[0].runs[0]._element.find(qn("w:rPr")).find(qn("w:rFonts"))
    assert fonts.get(qn("w:ascii")) == "Times New Roman"


def test_doc_upload_converts_after_collabora(monkeypatch):
    _enable(monkeypatch)
    seen = {}

    def fake_convert(file_bytes, src_ext, target_format, timeout):
        seen["ext"] = src_ext
        seen["target"] = target_format
        seen["timeout"] = timeout
        assert file_bytes == b"legacy-doc"
        return _docx()

    monkeypatch.setattr("app.main.convert_with_collabora", fake_convert)
    response = TestClient(app).post(
        "/api/legacy-convert",
        files={"file": ("cong-van.doc", b"legacy-doc", "application/msword")},
    )
    assert response.status_code == 200
    assert seen == {"ext": ".doc", "target": "docx", "timeout": load_legacy_config().collabora_timeout_seconds}
    opened = Document(BytesIO(base64.b64decode(response.json()["docx_base64"])))
    assert opened.paragraphs[0].text == EXPECTED
    assert "legacy-doc" not in response.text


def test_oversize_upload_is_rejected(monkeypatch):
    _enable(monkeypatch)
    response = TestClient(app).post(
        "/api/legacy-convert",
        files={"file": ("lon.docx", b"x" * (MAX_UPLOAD_BYTES + 1), _DOCX)},
    )
    assert response.status_code == 413

"""Collabora convert-to is mocked. Pytest does not pull the image."""

from __future__ import annotations

import logging
from io import BytesIO

import httpx
from docx import Document
from fastapi.testclient import TestClient

from app.collabora import PDF_SKIPPED_WARNING, convert_office
from app.uploads import DOC_PENDING_WARNING
from app.limits import MAX_UPLOAD_BYTES
from app.main import app
from app.redact import RedactAccessToken

_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_BODY = "Câu bí mật 8891 không được ghi log."


def _docx(text: str = "Xin chao") -> bytes:
    doc = Document()
    doc.add_paragraph(text)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _client() -> TestClient:
    return TestClient(app)


def test_unconfigured_pdf_check_does_not_open_a_socket(monkeypatch):
    monkeypatch.delenv("COLLABORA_URL", raising=False)

    def fail_post(*_args, **_kwargs):
        raise AssertionError("network")

    monkeypatch.setattr("app.collabora._post", fail_post)
    response = _client().post(
        "/api/normalize",
        files={"file": ("mau.docx", _docx(), _DOCX)},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["pdf_check"] == {"status": "skipped", "warning": None}
    assert PDF_SKIPPED_WARNING not in body["warnings"]
    assert body["docx_base64"]


def test_pdf_check_ok_when_collabora_returns_pdf(monkeypatch):
    monkeypatch.setenv("COLLABORA_URL", "http://collabora:9980")
    seen = {}

    def fake_post(url, files, timeout):
        seen["url"] = url
        seen["name"] = files["data"][0]
        seen["connect"] = timeout.connect
        seen["read"] = timeout.read
        return httpx.Response(200, content=b"%PDF-1.7 mock")

    monkeypatch.setattr("app.collabora._post", fake_post)
    response = _client().post(
        "/api/normalize",
        files={"file": ("mau.docx", _docx(), _DOCX)},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["pdf_check"] == {"status": "ok", "warning": None}
    assert PDF_SKIPPED_WARNING not in body["warnings"]
    assert body["docx_base64"]
    assert seen["url"] == "http://collabora:9980/cool/convert-to/pdf"
    assert seen["connect"] == 2.0
    assert seen["read"] == 45.0


def test_pdf_check_skips_with_a_warning_when_collabora_errors(monkeypatch):
    monkeypatch.setenv("COLLABORA_URL", "http://collabora:9980")

    def fake_post(*_args, **_kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr("app.collabora._post", fake_post)
    response = _client().post(
        "/api/normalize",
        files={"file": ("mau.docx", _docx(), _DOCX)},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["pdf_check"] == {"status": "skipped", "warning": PDF_SKIPPED_WARNING}
    assert PDF_SKIPPED_WARNING not in body["warnings"]
    assert body["docx_base64"]


def test_docx_endpoints_do_not_call_collabora(monkeypatch):
    monkeypatch.setenv("COLLABORA_URL", "http://collabora:9980")

    def fail_post(*_args, **_kwargs):
        raise AssertionError("docx must not be converted")

    monkeypatch.setattr("app.collabora._post", fail_post)
    client = _client()
    payload = _docx()

    analyzed = client.post("/api/analyze", files={"file": ("mau.docx", payload, _DOCX)})
    assert analyzed.status_code == 200
    assert "issues" in analyzed.json()

    fixed = client.post("/api/fix", files={"file": ("mau.docx", payload, _DOCX)})
    assert fixed.status_code == 200
    assert fixed.content[:2] == b"PK"

    converted = client.post("/api/convert", files={"file": ("mau.docx", payload, _DOCX)})
    assert converted.status_code == 200
    assert converted.content == payload


def test_doc_upload_converts_then_analyzes(monkeypatch):
    monkeypatch.setenv("COLLABORA_URL", "http://collabora:9980")
    docx = _docx(_BODY)
    seen = {}

    def fake_post(url, files, timeout):
        seen["url"] = url
        seen["upload_name"] = files["data"][0]
        assert timeout.connect == 2.0
        return httpx.Response(200, content=docx)

    monkeypatch.setattr("app.collabora._post", fake_post)
    response = _client().post(
        "/api/analyze",
        files={"file": ("cong-van.doc", b"\xd0\xcf\x11\xe0not-a-real-doc", "application/msword")},
    )

    assert response.status_code == 200
    assert "issues" in response.json()
    assert seen["url"] == "http://collabora:9980/cool/convert-to/docx"
    assert seen["upload_name"] == "cong-van.doc"


def _doc_file():
    return {"file": ("cong-van.doc", b"\xd0\xcf\x11\xe0doc", "application/msword")}


def test_doc_is_accepted_when_collabora_is_down(monkeypatch):
    monkeypatch.setenv("COLLABORA_URL", "http://collabora:9980")

    def fake_post(*_args, **_kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr("app.collabora._post", fake_post)
    client = _client()
    for path in ("/api/analyze", "/api/fix", "/api/normalize", "/api/convert"):
        accepted = client.post(path, files=_doc_file())
        assert accepted.status_code == 200, path
        body = accepted.json()
        assert body["converted"] is False
        assert body["warning"] == DOC_PENDING_WARNING
        assert body["filename"] == "cong-van.doc"
        assert _BODY not in accepted.text

    ok = client.post("/api/fix", files={"file": ("mau.docx", _docx(), _DOCX)})
    assert ok.status_code == 200
    assert ok.content[:2] == b"PK"


def test_doc_is_accepted_when_collabora_is_unset(monkeypatch):
    monkeypatch.delenv("COLLABORA_URL", raising=False)

    def fail_post(*_args, **_kwargs):
        raise AssertionError("network")

    monkeypatch.setattr("app.collabora._post", fail_post)
    response = _client().post("/api/analyze", files=_doc_file())
    assert response.status_code == 200
    assert response.json()["warning"] == DOC_PENDING_WARNING


def test_oversized_doc_is_rejected_before_convert(monkeypatch):
    monkeypatch.setenv("COLLABORA_URL", "http://collabora:9980")

    def fail_post(*_args, **_kwargs):
        raise AssertionError("too big to send")

    monkeypatch.setattr("app.collabora._post", fail_post)
    response = _client().post(
        "/api/convert",
        files={"file": ("lon.doc", b"x" * (MAX_UPLOAD_BYTES + 1), "application/msword")},
    )
    assert response.status_code == 413


def test_convert_does_not_follow_redirects(monkeypatch):
    captured = {}

    def fake_post(url, files, timeout, follow_redirects):
        captured["follow"] = follow_redirects
        captured["url"] = url
        return httpx.Response(200, content=b"%PDF-1.4")

    monkeypatch.setenv("COLLABORA_URL", "http://collabora:9980")
    monkeypatch.setattr("app.collabora.httpx.post", fake_post)
    convert_office(b"PK\x03\x04docx", "pdf", "vanban.docx")
    assert captured["follow"] is False
    assert captured["url"] == "http://collabora:9980/cool/convert-to/pdf"


def test_access_log_redacts_the_token():
    filt = RedactAccessToken()
    record = logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='%s',
        args=('GET /wopi/files/abc?access_token=super-secret HTTP/1.1',),
        exc_info=None,
    )
    record.request_line = "GET /wopi/files/abc?access_token=super-secret HTTP/1.1"
    assert filt.filter(record) is True
    assert "super-secret" not in record.request_line
    assert "REDACTED" in record.request_line
    assert "super-secret" not in record.args[0]

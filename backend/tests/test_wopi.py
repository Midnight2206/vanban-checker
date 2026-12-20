"""WOPI host with Collabora absent. Tokens are signed, short-lived, and bound to one file."""

from __future__ import annotations

import base64
import logging
import os
import time
from io import BytesIO
from urllib.parse import parse_qs, urlparse

from docx import Document
from fastapi.testclient import TestClient

from app.editor.store import get_store
from app.editor.tokens import file_id_from_token, issue_token
from app.main import app

_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_SECRET_SENTENCE = "Noi dung 7741 khong duoc log."
_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def _signature_bytes(token: str) -> bytes:
    signature = token.split(".", 1)[1]
    pad = "=" * (-len(signature) % 4)
    return base64.urlsafe_b64decode(signature + pad)


def _tamper_signature(token: str) -> str:
    """Flip a kept bit of the HMAC. The last character of SHA-256 has two spare bits."""
    body, signature = token.split(".", 1)
    index = _B64.index(signature[-1])
    signature = signature[:-1] + _B64[(index + 4) % 64]
    return f"{body}.{signature}"


def _docx(text: str = "Xin chao") -> bytes:
    doc = Document()
    doc.add_paragraph(text)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _env(monkeypatch, tmp_path):
    monkeypatch.setenv("WOPI_SECRET", "test-secret")
    monkeypatch.setenv("WOPI_SRC_BASE", "http://backend:8000")
    monkeypatch.setenv("EDITOR_PUBLIC_ORIGIN", "http://localhost:4100")
    monkeypatch.setenv("EDITOR_STORAGE_DIR", str(tmp_path))
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:4100,http://127.0.0.1:4100")
    monkeypatch.delenv("COLLABORA_URL", raising=False)


def _session(
    client: TestClient,
    content: bytes | None = None,
    name: str = "mau.docx",
    origin: str | None = None,
) -> dict:
    headers = {"Origin": origin} if origin else None
    response = client.post(
        "/api/editor/session",
        files={"file": (name, content if content is not None else _docx(), _DOCX)},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_session_token_is_bound_and_iframe_stays_same_origin(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    body = _session(_client())
    assert body["iframe_path"].startswith("/browser/dist/cool.html?")
    parsed = urlparse(body["iframe_path"])
    query = parse_qs(parsed.query)
    assert query["lang"] == ["vi"]
    assert query["WOPISrc"] == [f"http://backend:8000/wopi/files/{body['file_id']}"]
    assert query["access_token"] == [body["access_token"]]
    assert file_id_from_token(body["access_token"], "test-secret") == body["file_id"]
    assert file_id_from_token(body["access_token"], "other-secret") is None


def test_postmessage_origin_follows_the_browser(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    client = _client()
    opened = _session(client, origin="http://127.0.0.1:4100")
    info = client.get(
        f"/wopi/files/{opened['file_id']}",
        params={"access_token": opened["access_token"]},
    )
    assert info.json()["PostMessageOrigin"] == "http://127.0.0.1:4100"

    evil = _session(client, origin="https://evil.example")
    blocked = client.get(
        f"/wopi/files/{evil['file_id']}",
        params={"access_token": evil["access_token"]},
        headers={"Origin": "https://evil.example"},
    )
    assert blocked.json()["PostMessageOrigin"] == "http://localhost:4100"


def test_check_get_put_round_trip(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    client = _client()
    opened = _session(client, _docx("ban goc"))
    file_id = opened["file_id"]
    token = opened["access_token"]

    info = client.get(
        "/wopi/files/" + file_id,
        params={"access_token": token},
        headers={"Origin": "https://evil.example"},
    )
    assert info.status_code == 200
    payload = info.json()
    assert payload["BaseFileName"] == "mau.docx"
    assert payload["UserCanWrite"] is True
    assert payload["SupportsUpdate"] is True
    assert payload["SupportsLocks"] is False
    assert payload["UserCanNotWriteRelative"] is True
    assert payload["PostMessageOrigin"] == "http://localhost:4100"
    assert payload["Version"] == "1"

    fetched = client.get(f"/wopi/files/{file_id}/contents", params={"access_token": token})
    assert fetched.status_code == 200
    assert fetched.content[:2] == b"PK"

    edited = _docx("ban da sua")
    saved = client.post(
        f"/wopi/files/{file_id}/contents",
        params={"access_token": token},
        content=edited,
        headers={"X-WOPI-Override": "PUT"},
    )
    assert saved.status_code == 200
    assert saved.headers["x-wopi-itemversion"] == "2"

    again = client.get(
        f"/api/editor/files/{file_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert again.status_code == 200
    assert again.content == edited
    assert "mau.docx" in again.headers["content-disposition"]


def test_token_rejects_other_file_tamper_and_expiry(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    monkeypatch.setattr("app.editor.tokens.time.time", lambda: 1_700_000_000)
    client = _client()
    first = _session(client, name="mot.docx")
    second = _session(client, name="hai.docx")

    cross = client.get(
        f"/wopi/files/{second['file_id']}",
        params={"access_token": first["access_token"]},
    )
    assert cross.status_code == 401

    forged = _tamper_signature(first["access_token"])
    assert forged.split(".", 1)[0] == first["access_token"].split(".", 1)[0]
    assert _signature_bytes(forged) != _signature_bytes(first["access_token"])
    assert file_id_from_token(forged, "test-secret") is None
    bad = client.get(f"/wopi/files/{first['file_id']}/contents", params={"access_token": forged})
    assert bad.status_code == 401

    monkeypatch.setattr("app.editor.tokens.time.time", lambda: 1_700_000_000 + 4000)
    expired = client.get(
        f"/wopi/files/{first['file_id']}",
        params={"access_token": first["access_token"]},
    )
    assert expired.status_code == 401
    assert expired.json()["detail"] == "Không có quyền mở tệp."


def test_put_refuses_locks_and_oversized_bodies(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    client = _client()
    opened = _session(client)
    url = f"/wopi/files/{opened['file_id']}/contents"
    locked = client.post(url, params={"access_token": opened["access_token"]}, headers={"X-WOPI-Override": "LOCK"})
    assert locked.status_code == 501

    huge = client.post(
        url,
        params={"access_token": opened["access_token"]},
        content=b"x" * (15 * 1024 * 1024 + 1),
        headers={"X-WOPI-Override": "PUT"},
    )
    assert huge.status_code == 413
    kept = client.get(url, params={"access_token": opened["access_token"]})
    assert kept.content[:2] == b"PK"


def test_missing_secret_blocks_the_editor_only(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    monkeypatch.delenv("WOPI_SECRET", raising=False)
    client = _client()
    denied = client.post("/api/editor/session", files={"file": ("mau.docx", _docx(), _DOCX)})
    assert denied.status_code == 503
    still = client.post("/api/analyze", files={"file": ("mau.docx", _docx(), _DOCX)})
    assert still.status_code == 200


def test_cleanup_removes_expired_files(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    store = get_store()
    stored = store.create("mau.docx", _docx(), max_age=3600)
    folder = tmp_path / stored.file_id
    old = time.time() - 10_000
    os.utime(folder, (old, old))
    store.cleanup(60)
    assert store.read(stored.file_id) is None


def test_session_does_not_log_document_text(monkeypatch, tmp_path, caplog):
    _env(monkeypatch, tmp_path)
    caplog.set_level(logging.DEBUG)
    _session(_client(), _docx(_SECRET_SENTENCE))
    assert "7741" not in caplog.text


def test_issue_token_expiry_is_short():
    token, expires_at = issue_token("a" * 32, "test-secret", now=100, ttl=1800)
    assert expires_at - 100 == 1800
    assert file_id_from_token(token, "test-secret", now=100 + 1800) is None
    assert file_id_from_token(token, "test-secret", now=100 + 1799) == "a" * 32


def _client() -> TestClient:
    return TestClient(app)

"""Close, download, and idle timer for the editor session. Document text is not logged."""

from __future__ import annotations

import json
import logging
from io import BytesIO
from pathlib import Path

from docx import Document
from fastapi.testclient import TestClient

from app.editor.idle import IDLE_GRACE_SECONDS
from app.main import app

_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_SECRET = "Noi dung 8842 khong duoc log."


class _Clock:
    def __init__(self, value: float):
        self.value = value

    def __call__(self) -> float:
        return self.value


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
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:4100")
    monkeypatch.delenv("COLLABORA_URL", raising=False)


def _client() -> TestClient:
    return TestClient(app)


def _session(client: TestClient, content: bytes | None = None, name: str = "mau.docx") -> dict:
    response = client.post(
        "/api/editor/session",
        files={"file": (name, content if content is not None else _docx(), _DOCX)},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_settings_default_round_trip_and_reject(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    client = _client()
    defaults = client.get("/api/editor/settings")
    assert defaults.status_code == 200
    assert defaults.json() == {
        "autosave": True,
        "autosave_seconds": 60,
        "idle_seconds": 900,
        "warn_seconds": 60,
    }

    saved = client.put(
        "/api/editor/settings",
        json={"autosave": False, "autosave_seconds": 30, "idle_seconds": 300, "warn_seconds": 45},
    )
    assert saved.status_code == 200
    assert saved.json()["autosave"] is False
    assert saved.json()["idle_seconds"] == 300
    stored = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert stored["autosave_seconds"] == 30
    assert _SECRET not in (tmp_path / "settings.json").read_text(encoding="utf-8")

    again = client.get("/api/editor/settings")
    assert again.json()["autosave_seconds"] == 30

    rejected = client.put(
        "/api/editor/settings",
        json={"autosave": True, "autosave_seconds": 1, "idle_seconds": 900},
    )
    assert rejected.status_code == 400
    assert rejected.json()["detail"] == "Thời gian không hợp lệ."
    huge = client.put("/api/editor/settings", content=b"{" + b" " * 5000)
    assert huge.status_code == 400
    assert client.get("/api/editor/settings").json()["autosave_seconds"] == 30


def test_settings_without_secret_and_corrupt_file(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    monkeypatch.delenv("WOPI_SECRET", raising=False)
    (tmp_path / "settings.json").write_text("{", encoding="utf-8")
    client = _client()
    defaults = client.get("/api/editor/settings")
    assert defaults.status_code == 200
    assert defaults.json()["autosave"] is True
    denied = client.post("/api/editor/session", files={"file": ("mau.docx", _docx(), _DOCX)})
    assert denied.status_code == 503


def test_close_download_returns_the_same_uploaded_file(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    client = _client()
    original = _docx("ban goc")
    opened = _session(client, original, name="cong van.docx")
    file_id = opened["file_id"]
    token = opened["access_token"]
    info = client.get(f"/wopi/files/{file_id}", params={"access_token": token})
    assert info.json()["UserCanNotWriteRelative"] is True
    assert info.json()["UserCanRename"] is False

    relative = client.post(
        f"/wopi/files/{file_id}/contents",
        params={"access_token": token},
        content=b"other",
        headers={"X-WOPI-Override": "PUT_RELATIVE"},
    )
    assert relative.status_code == 501
    kept = client.get(f"/wopi/files/{file_id}/contents", params={"access_token": token})
    assert kept.content == original

    edited = _docx("ban da sua")
    saved = client.post(
        f"/wopi/files/{file_id}/contents",
        params={"access_token": token},
        content=edited,
        headers={"X-WOPI-Override": "PUT"},
    )
    assert saved.status_code == 200

    closed = client.post(f"/api/editor/files/{file_id}/close", headers=_auth(token))
    assert closed.status_code == 200
    assert closed.json()["open"] is False
    assert closed.json()["phase"] == "closed"
    assert _SECRET not in closed.text

    downloaded = client.get(f"/api/editor/files/{file_id}", headers=_auth(token))
    assert downloaded.status_code == 200
    assert downloaded.content == edited
    assert "cong%20van.docx" in downloaded.headers["content-disposition"]

    blocked = client.post(
        f"/wopi/files/{file_id}/contents",
        params={"access_token": token},
        content=_docx("lan nua"),
        headers={"X-WOPI-Override": "PUT"},
    )
    assert blocked.status_code == 404
    assert blocked.json()["detail"] == "Phiên đã đóng."
    still = client.get(f"/api/editor/files/{file_id}", headers=_auth(token))
    assert still.content == edited

    folders = [path for path in Path(tmp_path).iterdir() if path.is_dir()]
    assert [path.name for path in folders] == [file_id]

    analyzed = client.post(
        "/api/analyze",
        files={"file": ("cong van.docx", edited, _DOCX)},
        data={"standard_id": "nd30_2020"},
    )
    assert analyzed.status_code == 200
    fixed = client.post(
        "/api/fix",
        files={"file": ("cong van.docx", edited, _DOCX)},
        data={"standard_id": "nd30_2020", "rules": "margin_left"},
    )
    assert fixed.status_code == 200
    assert fixed.content[:2] == b"PK"


def test_idle_timer_warns_then_closes_without_logging_text(monkeypatch, tmp_path, caplog):
    _env(monkeypatch, tmp_path)
    clock = _Clock(1_700_000_000)
    monkeypatch.setattr("app.editor.clock.now", clock)
    client = _client()
    configured = client.put(
        "/api/editor/settings",
        json={"autosave": True, "autosave_seconds": 60, "idle_seconds": 600, "warn_seconds": 60},
    )
    assert configured.status_code == 200
    caplog.set_level(logging.DEBUG)
    opened = _session(client, _docx(_SECRET))
    file_id = opened["file_id"]
    token = opened["access_token"]

    fresh = client.get(f"/api/editor/files/{file_id}/status", headers=_auth(token))
    assert fresh.status_code == 200
    assert fresh.json()["phase"] == "open"
    assert fresh.json()["remaining_seconds"] == 600
    assert fresh.json()["open"] is True

    clock.value += 539
    assert client.get(f"/api/editor/files/{file_id}/status", headers=_auth(token)).json()["phase"] == "open"

    clock.value += 1
    warning = client.get(f"/api/editor/files/{file_id}/status", headers=_auth(token)).json()
    assert warning["phase"] == "warning"
    assert warning["remaining_seconds"] == 60
    assert warning["open"] is True

    resumed = client.post(f"/api/editor/files/{file_id}/activity", headers=_auth(token))
    assert resumed.status_code == 200
    assert resumed.json()["phase"] == "open"
    assert resumed.json()["remaining_seconds"] == 600

    clock.value += 100
    edited = _docx(_SECRET + " da sua")
    saved = client.post(
        f"/wopi/files/{file_id}/contents",
        params={"access_token": token},
        content=edited,
        headers={"X-WOPI-Override": "PUT"},
    )
    assert saved.status_code == 200
    after_save = client.get(f"/api/editor/files/{file_id}/status", headers=_auth(token)).json()
    assert after_save["phase"] == "open"
    assert after_save["remaining_seconds"] == 500

    clock.value += 500
    due = client.get(f"/api/editor/files/{file_id}/status", headers=_auth(token)).json()
    assert due["phase"] == "due"
    assert due["remaining_seconds"] == 0
    assert due["open"] is True
    late = client.post(f"/api/editor/files/{file_id}/activity", headers=_auth(token))
    assert late.status_code == 409
    still_due = client.get(f"/wopi/files/{file_id}/contents", params={"access_token": token})
    assert still_due.status_code == 200
    assert still_due.content == edited

    clock.value += IDLE_GRACE_SECONDS
    ended = client.get(f"/api/editor/files/{file_id}/status", headers=_auth(token))
    assert ended.json()["phase"] == "closed"
    assert ended.json()["open"] is False
    assert ended.json()["remaining_seconds"] is None
    refused = client.post(
        f"/wopi/files/{file_id}/contents",
        params={"access_token": token},
        content=_docx("qua han"),
        headers={"X-WOPI-Override": "PUT"},
    )
    assert refused.status_code == 404
    downloaded = client.get(f"/api/editor/files/{file_id}", headers=_auth(token))
    assert downloaded.status_code == 200
    assert downloaded.content == edited
    assert _SECRET not in ended.text
    assert _SECRET not in caplog.text
    assert "8842" not in caplog.text


def test_idle_off_stays_open_and_explicit_close_still_downloads(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path)
    clock = _Clock(1_800_000_000)
    monkeypatch.setattr("app.editor.clock.now", clock)
    client = _client()
    client.put(
        "/api/editor/settings",
        json={"autosave": True, "autosave_seconds": 15, "idle_seconds": 0, "warn_seconds": 60},
    )
    opened = _session(client, _docx("giu"))
    file_id = opened["file_id"]
    token = opened["access_token"]
    clock.value += 10_000
    status = client.get(f"/api/editor/files/{file_id}/status", headers=_auth(token))
    assert status.json()["phase"] == "open"
    assert status.json()["remaining_seconds"] is None
    fetched = client.get(f"/wopi/files/{file_id}/contents", params={"access_token": token})
    assert fetched.status_code == 200

    closed = client.post(f"/api/editor/files/{file_id}/close", headers=_auth(token))
    assert closed.json()["phase"] == "closed"
    body = client.get(f"/api/editor/files/{file_id}", headers=_auth(token))
    assert body.content == fetched.content

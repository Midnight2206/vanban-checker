"""The legacy client retries and validates. HTTP is still convert_office."""

from __future__ import annotations

import threading
import time
from io import BytesIO

import httpx
import pytest
from docx import Document

from app.collabora import CollaboraError
from app.engine.collabora_client import CollaboraClientError, convert
from app.engine.legacy_config import load_legacy_config
from dataclasses import replace


def _docx() -> bytes:
    document = Document()
    document.add_paragraph("Xin chao")
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _config(**overrides):
    config = load_legacy_config()
    return replace(config, enabled=True, collabora_url="http://collabora.test:9980", **overrides)


def _patch_config(monkeypatch, **overrides):
    config = _config(**overrides)
    monkeypatch.setattr("app.engine.legacy_config.load_legacy_config", lambda: config)
    return config


def test_convert_posts_through_convert_office_and_checks_health(monkeypatch):
    _patch_config(monkeypatch, collabora_retries=0)
    seen = {}

    def fake_post(url, files, timeout):
        seen["url"] = url
        seen["name"] = files["data"][0]
        seen["read"] = timeout.read
        return httpx.Response(200, content=_docx())

    def fake_probe(base_url, timeout):
        seen["health"] = base_url
        seen["follow_checked"] = True

    monkeypatch.setattr("app.collabora._post", fake_post)
    monkeypatch.setattr("app.collabora.probe_collabora", fake_probe)
    data = convert(b"doc-bytes", ".doc", "docx", 12)
    assert Document(BytesIO(data)).paragraphs[0].text == "Xin chao"
    assert seen["url"] == "http://collabora.test:9980/cool/convert-to/docx"
    assert seen["name"] == "upload.doc"
    assert seen["read"] == 12
    assert seen["health"] == "http://collabora.test:9980"


def test_retries_5xx_and_timeout_but_not_4xx(monkeypatch):
    _patch_config(monkeypatch, collabora_retries=1, collabora_backoff_seconds=0.01)
    calls = {"n": 0}
    sleeps = []

    def flaky(*_args, **_kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise CollaboraError("status", status_code=503)
        return _docx()

    monkeypatch.setattr("app.collabora.convert_office", flaky)
    monkeypatch.setattr("app.collabora.probe_collabora", lambda *_args, **_kwargs: None)
    monkeypatch.setattr("app.engine.collabora_client.time.sleep", lambda delay: sleeps.append(delay))
    assert convert(b"doc-bytes", ".doc", "docx", 5)[:2] == b"PK"
    assert calls["n"] == 2
    assert sleeps == [0.01]

    calls["n"] = 0

    def rejected(*_args, **_kwargs):
        calls["n"] += 1
        raise CollaboraError("status", status_code=400)

    monkeypatch.setattr("app.collabora.convert_office", rejected)
    with pytest.raises(CollaboraClientError, match="từ chối"):
        convert(b"doc-bytes", ".doc", "docx", 5)
    assert calls["n"] == 1

    calls["n"] = 0

    def timed_out(*_args, **_kwargs):
        calls["n"] += 1
        if calls["n"] < 2:
            raise CollaboraError("timeout")
        return _docx()

    monkeypatch.setattr("app.collabora.convert_office", timed_out)
    assert convert(b"doc-bytes", ".doc", "docx", 5)[:2] == b"PK"
    assert calls["n"] == 2


def test_health_failure_and_unreadable_docx_do_not_hide_the_error(monkeypatch):
    _patch_config(monkeypatch, collabora_retries=2)

    def fail_health(*_args, **_kwargs):
        raise CollaboraError("network")

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("posted")

    monkeypatch.setattr("app.collabora.probe_collabora", fail_health)
    monkeypatch.setattr("app.collabora.convert_office", fail_if_called)
    with pytest.raises(CollaboraClientError):
        convert(b"doc-bytes", ".doc", "docx", 5)

    monkeypatch.setattr("app.collabora.probe_collabora", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "app.collabora.convert_office",
        lambda *_a, **_k: b"PK\x03\x04not-a-docx",
    )
    with pytest.raises(CollaboraClientError, match="không đọc được"):
        convert(b"doc-bytes", ".doc", "docx", 5)


def test_oversize_input_is_rejected_before_http(monkeypatch):
    config = _patch_config(monkeypatch)

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("posted")

    monkeypatch.setattr("app.collabora.convert_office", fail_if_called)
    monkeypatch.setattr("app.collabora.probe_collabora", fail_if_called)
    with pytest.raises(CollaboraClientError, match="15 MB"):
        convert(b"x" * (config.max_upload_bytes + 1), ".doc", "docx", 5)


def test_semaphore_caps_concurrent_conversions(monkeypatch):
    _patch_config(monkeypatch, max_concurrency=1, collabora_retries=0, collabora_backoff_seconds=0)
    monkeypatch.setattr("app.collabora.probe_collabora", lambda *_a, **_k: None)
    state = {"current": 0, "peak": 0}
    lock = threading.Lock()

    def slow(*_args, **_kwargs):
        with lock:
            state["current"] += 1
            state["peak"] = max(state["peak"], state["current"])
        time.sleep(0.05)
        with lock:
            state["current"] -= 1
        return _docx()

    monkeypatch.setattr("app.collabora.convert_office", slow)
    errors = []

    def worker():
        try:
            convert(b"doc-bytes", ".doc", "docx", 5)
        except Exception as exc:  # noqa: BLE001 - the thread must report it
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert state["peak"] == 1

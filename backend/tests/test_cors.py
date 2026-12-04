from fastapi.testclient import TestClient

from app.main import app, cors_origins


def test_health_allows_local_frontend_origin():
    client = TestClient(app)
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_origins_reads_env(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3010, http://127.0.0.1:3010")

    assert cors_origins() == ["http://localhost:3010", "http://127.0.0.1:3010"]


def test_http_app_uses_cors_origins_set_before_import(monkeypatch):
    origin = "http://localhost:4100"
    monkeypatch.setenv("CORS_ORIGINS", origin)
    import importlib
    import app.main as main

    importlib.reload(main)
    try:
        client = TestClient(main.app)
        response = client.get("/health", headers={"Origin": origin})
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
    finally:
        monkeypatch.undo()
        importlib.reload(main)

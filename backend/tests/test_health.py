from fastapi.testclient import TestClient

from app.main import app


def test_health():
    with TestClient(app) as client:
        r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_swagger_does_not_shadow_docs_api():
    with TestClient(app) as client:
        assert client.get("/api/swagger").status_code == 200
        assert client.get("/api/docs").status_code == 401  # the documents API, not Swagger

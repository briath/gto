from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_kb_runtime_health_endpoint_returns_database_and_fill_report():
    response = client.get("/knowledge-base/runtime-health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["database"]["reachable"] is True
    assert "solutions" in body["counts"]
    assert "totals" in body["fill"]

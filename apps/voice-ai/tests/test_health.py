from fastapi.testclient import TestClient

from agent.main import app


def test_health() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["trial"]["live_calls"] == 0

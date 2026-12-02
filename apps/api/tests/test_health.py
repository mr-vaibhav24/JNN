from typing import Literal

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def client(environment: Literal["development", "production"]) -> TestClient:
    settings = Settings(environment=environment, allowed_origins=["http://localhost:3000"])
    return TestClient(create_app(settings))


def test_health() -> None:
    response = client("production").get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
def test_docs_are_hidden_in_production(path: str) -> None:
    assert client("production").get(path).status_code == 404
    assert client("development").get(path).status_code == 200


def test_unknown_website_is_not_allowed() -> None:
    response = client("production").get("/health", headers={"Origin": "https://bad.test"})
    assert "access-control-allow-origin" not in response.headers


def test_known_website_is_allowed() -> None:
    response = client("production").get("/health", headers={"Origin": "http://localhost:3000"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"

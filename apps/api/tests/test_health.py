from typing import Literal

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.main import create_app


def client(environment: Literal["development", "production"]) -> TestClient:
    settings = Settings(
        environment=environment,
        allowed_origins=["http://localhost:3000"],
        app_database_url=None,
        public_database_url=None,
        jobs_database_url=None,
        auth_database_url=None,
    )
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


def test_not_ready_without_a_database() -> None:
    response = client("production").get("/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "not_ready"}


def test_one_database_url_alone_is_refused() -> None:
    settings = Settings(
        app_database_url=SecretStr("postgresql+asyncpg://jnn_app:x@127.0.0.1/x"),
        public_database_url=None,
        jobs_database_url=None,
        auth_database_url=None,
    )
    with pytest.raises(ValueError, match="all four"):
        create_app(settings)


def test_passwords_are_hidden() -> None:
    settings = Settings(app_database_url=SecretStr("postgresql://u:hunter2@h/d"))
    assert "hunter2" not in repr(settings)

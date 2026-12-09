"""Only the listed websites may call the backend from a browser."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

PAGES = "https://jvnvn.github.io"


def client() -> TestClient:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        app_env="test",
        db_name="ims_test",
        cors_allowed_origins=f"{PAGES},http://localhost:5173",
    )
    return TestClient(create_app(settings))


def preflight(origin: str) -> dict[str, str]:
    response = client().options(
        "/api/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )
    return dict(response.headers)


def test_pages_origin_is_allowed() -> None:
    assert preflight(PAGES).get("access-control-allow-origin") == PAGES


def test_local_dev_origin_is_allowed() -> None:
    assert preflight("http://localhost:5173").get("access-control-allow-origin") == (
        "http://localhost:5173"
    )


def test_other_origin_is_rejected() -> None:
    assert "access-control-allow-origin" not in preflight("https://evil.example.org")


def test_real_request_from_other_origin_gets_no_permission_header() -> None:
    response = client().get("/api/health", headers={"Origin": "https://evil.example.org"})
    assert "access-control-allow-origin" not in response.headers


def test_no_wildcard_is_ever_sent() -> None:
    response = client().get("/api/health", headers={"Origin": PAGES})
    assert response.headers.get("access-control-allow-origin") == PAGES

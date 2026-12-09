"""The environment guards stop real and fake settings from being mixed."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from app.config import Settings


def make(**values: Any) -> Settings:
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


def test_live_requires_passwords_from_secret_store() -> None:
    with pytest.raises(ValidationError):
        make(app_env="live", db_host="/cloudsql/x:y:z", db_name="ims")


def test_live_refuses_local_database() -> None:
    with pytest.raises(ValidationError):
        make(
            app_env="live",
            db_host="127.0.0.1",
            db_name="ims",
            db_password="x",
            db_migrator_password="y",
        )


def test_live_refuses_test_database_name() -> None:
    with pytest.raises(ValidationError):
        make(
            app_env="live",
            db_host="/cloudsql/x:y:z",
            db_name="ims_test",
            db_password="x",
            db_migrator_password="y",
        )


def test_test_environment_requires_test_database_name() -> None:
    with pytest.raises(ValidationError):
        make(app_env="test", db_name="ims")


def test_development_refuses_remote_database() -> None:
    with pytest.raises(ValidationError):
        make(app_env="development", db_host="10.1.2.3")


def test_valid_live_settings_are_accepted() -> None:
    settings = make(
        app_env="live",
        db_host="/cloudsql/x:y:z",
        db_name="ims",
        db_password="x",
        db_migrator_password="y",
        cors_allowed_origins="https://example.org",
    )
    assert settings.app_env == "live"


# --- Encrypted database connection (DB_SSLMODE) ---


def test_sslmode_is_optional_on_this_computer() -> None:
    assert make(app_env="development").db_sslmode == "prefer"
    assert make(app_env="development", db_sslmode="disable").db_sslmode == "disable"


def test_sslmode_bad_value_is_refused() -> None:
    with pytest.raises(ValidationError):
        make(app_env="test", db_name="x_test", db_sslmode="maybe")


@pytest.mark.parametrize("mode", ["disable", "prefer"])
def test_remote_database_refuses_unencrypted_modes(mode: str) -> None:
    with pytest.raises(ValidationError):
        make(app_env="test", db_name="x_test", db_host="db.example.org", db_sslmode=mode)


def test_remote_database_accepts_require() -> None:
    settings = make(
        app_env="test", db_name="x_test", db_host="db.example.org", db_sslmode="require"
    )
    assert settings.db_sslmode == "require"


def test_sslmode_reaches_the_database_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    from app import db

    captured: dict[str, Any] = {}

    def fake_create_engine(url: Any, **kwargs: Any) -> object:
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(db, "create_engine", fake_create_engine)
    monkeypatch.setattr(
        db,
        "get_settings",
        lambda: make(
            app_env="test", db_name="x_test", db_host="db.example.org", db_sslmode="require"
        ),
    )
    db.get_engine.cache_clear()
    try:
        db.get_engine()
    finally:
        db.get_engine.cache_clear()
    assert captured["connect_args"]["sslmode"] == "require"


# --- Websites allowed to call the backend (CORS_ALLOWED_ORIGINS) ---


@pytest.mark.parametrize(
    "bad", ["*", "https://*.example.org", "jvnvn.github.io", "https://jvnvn.github.io/ims/"]
)
def test_cors_refuses_wildcards_and_malformed_origins(bad: str) -> None:
    with pytest.raises(ValidationError):
        make(app_env="test", db_name="x_test", cors_allowed_origins=bad)


def test_live_cors_refuses_local_and_plain_http_origins() -> None:
    live: dict[str, Any] = {
        "app_env": "live",
        "db_host": "/cloudsql/x:y:z",
        "db_name": "ims",
        "db_password": "x",
        "db_migrator_password": "y",
    }
    for bad in ("http://localhost:5173", "http://example.org"):
        with pytest.raises(ValidationError):
            make(**live, cors_allowed_origins=bad)

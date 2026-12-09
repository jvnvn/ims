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
    )
    assert settings.app_env == "live"

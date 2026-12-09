"""Settings, read from environment variables only. No secret is ever written in code.

Three environments (APP_ENV):
  development  your own computer, local PostgreSQL, fake data only
  test         automated checks and the cloud test site, fake data only
  live         real customers. Every value comes from real environment variables that the cloud
               fills from Secret Manager. Local env files are never read in live.

For development and test, values come from `app/env/<APP_ENV>.env` (not saved in git) and can be
overridden by real environment variables.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

AppEnv = Literal["development", "test", "live"]

ENV_DIR = Path(__file__).resolve().parents[2] / "env"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class Settings(BaseSettings):
    app_env: AppEnv = "development"

    # Runtime database login (the backend uses this one). It must NOT be able to bypass
    # row-level security (see docs/RLS_TEST_PLAN.md).
    db_host: str = "127.0.0.1"
    db_port: int = 5433
    db_name: str = "ims_dev"
    db_user: str = "ims_app"
    db_password: str = ""

    # Migration login (only the migration tool uses this one, never the running backend).
    db_migrator_user: str = "ims_migrator"
    db_migrator_password: str = ""

    model_config = SettingsConfigDict(extra="ignore")

    @model_validator(mode="after")
    def _guard_environment(self) -> Settings:
        """Refuse mixes that could put real data in test or fake settings in live."""
        if self.app_env == "live":
            if not self.db_password or not self.db_migrator_password:
                raise ValueError("live: database passwords must be provided by Secret Manager")
            if self.db_host in LOCAL_HOSTS:
                raise ValueError("live: database host must not be a local computer")
            if self.db_name.endswith(("_dev", "_test")):
                raise ValueError("live: database name looks like a development or test database")
        elif self.app_env == "test":
            if not self.db_name.endswith("_test"):
                raise ValueError("test: database name must end with _test")
        else:  # development
            if self.db_host not in LOCAL_HOSTS:
                raise ValueError("development: database must be on this computer")
            if not self.db_name.endswith("_dev"):
                raise ValueError("development: database name must end with _dev")
        return self

    def database_url(self, *, migrator: bool = False) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.db_migrator_user if migrator else self.db_user,
            password=self.db_migrator_password if migrator else self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


def _env_file_for(app_env: str) -> Path | None:
    if app_env == "live":
        return None  # live never reads local files
    path = ENV_DIR / f"{app_env}.env"
    return path if path.is_file() else None


@lru_cache
def get_settings() -> Settings:
    app_env = os.environ.get("APP_ENV", "development")
    env_file = _env_file_for(app_env)
    return Settings(_env_file=env_file)  # type: ignore[call-arg]

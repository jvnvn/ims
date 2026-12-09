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
from urllib.parse import urlsplit

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

AppEnv = Literal["development", "test", "live"]
SslMode = Literal["disable", "prefer", "require", "verify-ca", "verify-full"]
ENCRYPTED_SSL_MODES = {"require", "verify-ca", "verify-full"}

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

    # Encrypted database connection (PostgreSQL "sslmode"). "prefer" = encrypt when the server
    # supports it (fine on your own computer). A database on another computer must use
    # "require" or stronger; this is checked below.
    db_sslmode: SslMode = "prefer"
    # Optional: where PostgreSQL finds the trusted certificate authorities when DB_SSLMODE is
    # verify-ca or verify-full. "system" means the computer's own trusted list (needs a recent
    # PostgreSQL client library). Empty = the library's default.
    db_sslrootcert: str = ""

    # Websites allowed to call this backend from a browser, comma separated, exact origins only
    # (for example https://jvnvn.github.io). No wildcard. Default: the local dev page only.
    cors_allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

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
        self._guard_database_encryption()
        self._guard_cors_origins()
        return self

    def _guard_database_encryption(self) -> None:
        is_local = self.db_host in LOCAL_HOSTS or self.db_host.startswith("/")  # "/" = socket
        if not is_local and self.db_sslmode not in ENCRYPTED_SSL_MODES:
            raise ValueError("a database on another computer needs DB_SSLMODE=require or stronger")

    def _guard_cors_origins(self) -> None:
        for origin in self.cors_origins:
            parts = urlsplit(origin)
            if "*" in origin:
                raise ValueError("CORS_ALLOWED_ORIGINS: wildcards are not allowed")
            if parts.scheme not in {"http", "https"} or not parts.netloc:
                raise ValueError(f"CORS_ALLOWED_ORIGINS: not a valid origin: {origin!r}")
            if parts.path or parts.query or parts.fragment or origin.endswith("/"):
                raise ValueError(f"CORS_ALLOWED_ORIGINS: origin must have no path: {origin!r}")
            if self.app_env == "live" and parts.scheme != "https":
                raise ValueError("live: CORS origins must use https")
            if self.app_env == "live" and parts.hostname in LOCAL_HOSTS:
                raise ValueError("live: CORS origins must not be a local computer")

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    def database_url(self, *, migrator: bool = False) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.db_migrator_user if migrator else self.db_user,
            password=self.db_migrator_password if migrator else self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    def connect_args(self, *, timeout: int = 3) -> dict[str, str | int]:
        """Extra connection options for the database driver (encryption and time limit)."""
        args: dict[str, str | int] = {"connect_timeout": timeout, "sslmode": self.db_sslmode}
        if self.db_sslrootcert:
            args["sslrootcert"] = self.db_sslrootcert
        return args


def _env_file_for(app_env: str) -> Path | None:
    if app_env == "live":
        return None  # live never reads local files
    if os.environ.get("IMS_IGNORE_ENV_FILE") == "1":
        return None  # used by the remote migration helper so local passwords are never mixed in
    path = ENV_DIR / f"{app_env}.env"
    return path if path.is_file() else None


@lru_cache
def get_settings() -> Settings:
    app_env = os.environ.get("APP_ENV", "development")
    env_file = _env_file_for(app_env)
    return Settings(_env_file=env_file)  # type: ignore[call-arg]

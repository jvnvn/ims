"""Backend entry point. Phase 0: only a health check, no business features."""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import __version__
from app.config import Settings, get_settings
from app.db import database_is_reachable


class Health(BaseModel):
    status: Literal["ok", "down"]
    database: Literal["ok", "unreachable"]
    environment: str
    version: str


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    application = FastAPI(title="IMS backend", version=__version__, docs_url=None, redoc_url=None)
    # Only the listed websites may call the backend from a browser. No wildcard, no cookies.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        allow_headers=["Authorization", "Content-Type"],
        allow_credentials=False,
    )

    @application.get("/api/health", response_model=Health)
    def health(response: Response) -> Health:
        """Is the backend running, and can it reach its database?"""
        db_ok = database_is_reachable()
        if not db_ok:
            response.status_code = 503
        return Health(
            status="ok" if db_ok else "down",
            database="ok" if db_ok else "unreachable",
            environment=settings.app_env,
            version=__version__,
        )

    return application


app = create_app()

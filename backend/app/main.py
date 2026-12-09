"""Backend entry point. Phase 0: only a health check, no business features."""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, Response
from pydantic import BaseModel

from app import __version__
from app.config import get_settings
from app.db import database_is_reachable

app = FastAPI(title="IMS backend", version=__version__, docs_url=None, redoc_url=None)


class Health(BaseModel):
    status: Literal["ok", "down"]
    database: Literal["ok", "unreachable"]
    environment: str
    version: str


@app.get("/api/health", response_model=Health)
def health(response: Response) -> Health:
    """Is the backend running, and can it reach its database?"""
    db_ok = database_is_reachable()
    if not db_ok:
        response.status_code = 503
    return Health(
        status="ok" if db_ok else "down",
        database="ok" if db_ok else "unreachable",
        environment=get_settings().app_env,
        version=__version__,
    )

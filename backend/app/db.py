"""Database connection. Phase 0 only needs a connection check."""

from __future__ import annotations

from functools import lru_cache

from sqlalchemy import Engine, create_engine, text

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    return create_engine(
        settings.database_url(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3, "sslmode": settings.db_sslmode},
    )


def database_is_reachable() -> bool:
    """True when the backend can log in to PostgreSQL and run a trivial query."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        return False
    return True

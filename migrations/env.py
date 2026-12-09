"""Alembic environment. Runs migrations with the migration login, never the app login."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.config import get_settings

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Phase 0 has no tables, so there is no model metadata yet.
target_metadata = None


def run_migrations_online() -> None:
    engine = create_engine(get_settings().database_url(migrator=True), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()

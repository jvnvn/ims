"""Empty first migration (Phase 0).

Creates no tables. It only proves the migration tool can log in and record a version.
Real tables start in Phase 1.

Revision ID: 0001
Revises:
Create Date: 2026-12-09
"""

from __future__ import annotations

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

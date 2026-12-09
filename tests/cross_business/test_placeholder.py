"""Cross-business test suite: skeleton (Phase 0).

This suite runs before EVERY release. Its job (from Phase 1 on) is to log in as Business A and
try to read or change Business B's data on every endpoint, every table and every file route.
The plan for these tests is in docs/RLS_TEST_PLAN.md.

Phase 0 has no business tables, so the single test below is a placeholder. It proves the
framework runs in the automated checks, and it checks the one thing that already exists:
the backend's database login must not be able to skip row-level security
(security design, layer 3).
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.db import get_engine

pytestmark = pytest.mark.cross_business


def test_placeholder_app_login_cannot_bypass_row_level_security() -> None:
    with get_engine().connect() as conn:
        row = conn.execute(
            text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        ).one()
    assert row.rolsuper is False
    assert row.rolbypassrls is False

"""Shared test setup. Tests always run in the `test` environment against the `ims_test` database."""

from __future__ import annotations

import os

# Must be set before the app reads its settings.
os.environ["APP_ENV"] = "test"

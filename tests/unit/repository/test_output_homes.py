"""Tests that the test harness keeps its own output inside `build/` or outside the checkout."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest
from hypothesis import settings

from tests._factories import repository_root
from tests._pytest_reporting_helpers import _REPORT_DIR_ENV
from tests._pytest_reporting_helpers import _resolve_report_dir

# ============================================================================
# Test Data
# ============================================================================

HYPOTHESIS_PROFILE = "di-effect"

# ============================================================================
# Helpers
# ============================================================================


def _outside_the_checkout_or_in_build(path: Path) -> bool:
    """Return whether a path is outside the checkout or inside its `build/` directory."""
    root = repository_root()
    resolved = path.resolve()
    return not resolved.is_relative_to(root) or resolved.is_relative_to(root / "build")


# ============================================================================
# Tests
# ============================================================================


def test_child_interpreters_write_no_bytecode() -> None:
    assert os.environ.get("PYTHONDONTWRITEBYTECODE") == "1"


def test_hypothesis_database_stays_out_of_the_checkout() -> None:
    database = settings.get_profile(HYPOTHESIS_PROFILE).database
    assert _outside_the_checkout_or_in_build(Path(database.path))


def test_report_directory_defaults_to_test_evidence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(_REPORT_DIR_ENV, raising=False)
    assert _resolve_report_dir() == repository_root() / "build" / "evidence" / "tests"

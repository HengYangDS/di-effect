"""Tests for the optional-dependency aggregate of di-effect-governance."""

# ============================================================================
# Imports
# ============================================================================

import tomllib
from pathlib import Path

# ============================================================================
# Test Data
# ============================================================================

MANIFEST = (
    Path(__file__).resolve().parents[3] / "packages" / "di-effect-governance" / "pyproject.toml"
)
# ============================================================================
# Tests
# ============================================================================


def test_all_aggregate_lists_every_extra() -> None:
    extras = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["project"]["optional-dependencies"]
    aggregated = {entry.split("[", 1)[1].rstrip("]") for entry in extras["all"]}

    assert aggregated == set(extras) - {"all"}

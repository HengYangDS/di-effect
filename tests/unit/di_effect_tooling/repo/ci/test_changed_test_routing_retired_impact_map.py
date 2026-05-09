"""Tests for retired changed-test impact-map surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the repository root."""
    return Path(__file__).resolve().parents[5]


# ============================================================================
# Tests
# ============================================================================


def test_changed_test_impact_map_surfaces_are_retired() -> None:
    root = _repo_root()

    assert (root / '.config' / 'ci' / 'test-impact-map.toml').exists() is False
    assert (root / '.config' / 'ci' / 'test-impact-map.json').exists() is False

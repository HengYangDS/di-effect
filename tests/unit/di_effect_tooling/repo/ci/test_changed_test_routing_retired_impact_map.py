"""Tests for retired changed-test impact-map surfaces."""

# ============================================================================
# Imports
# ============================================================================

from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_changed_test_impact_map_surfaces_are_retired() -> None:
    root = repository_root()

    assert (root / '.config' / 'ci' / 'test-impact-map.toml').exists() is False
    assert (root / '.config' / 'ci' / 'test-impact-map.json').exists() is False

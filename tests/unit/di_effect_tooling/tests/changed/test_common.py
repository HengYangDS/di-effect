"""Tests for changed-scope path normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.tests.changed.common import prune_covered_paths

# ============================================================================
# Tests
# ============================================================================


def test_prune_covered_paths_removes_descendants(tmp_path: Path) -> None:
    """A selected parent test root should cover child test paths exactly once."""
    tests_root = tmp_path / 'tests'
    unit_root = tests_root / 'unit'
    test_file = unit_root / 'test_demo.py'
    test_file.parent.mkdir(parents=True)
    test_file.write_text('def test_demo():\n    assert True\n', encoding='utf-8')

    selected = prune_covered_paths([test_file, unit_root, tests_root, test_file])

    assert selected == [tests_root]

"""Tests for scripts.checks.check_ty_baseline."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_ty_baseline as module

# ============================================================================
# Tests
# ============================================================================


def test_defaults_come_from_policy():
    assert module.DEFAULT_BASELINE.as_posix() == module.TY_BASELINE_DEFAULT_PATH
    assert module.ALLOW_INCREASE_ENV == module.TY_BASELINE_ALLOW_INCREASE_ENV


def test_validate_diagnostics_detects_unsorted_and_duplicates():
    diagnostics = [
        {'path': 'b.py', 'line': 2, 'column': 1, 'severity': 'error', 'rule': 'x'},
        {'path': 'a.py', 'line': 1, 'column': 1, 'severity': 'error', 'rule': 'x'},
        {'path': 'a.py', 'line': 1, 'column': 1, 'severity': 'error', 'rule': 'x'},
    ]

    issues = module._validate_diagnostics(diagnostics)  # noqa: SLF001

    assert any('duplicate baseline entry' in issue for issue in issues)
    assert any('must be sorted' in issue for issue in issues)


def test_extract_diagnostics_requires_object_and_list(tmp_path: Path):
    path = tmp_path / 'ty-baseline.json'
    assert module._extract_diagnostics([], path) is None  # noqa: SLF001
    assert module._extract_diagnostics({}, path) is None  # noqa: SLF001

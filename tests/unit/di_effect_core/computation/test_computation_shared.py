"""Tests for computation marker contract helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_core.computation.marker_contracts as marker_contracts
from di_effect_core.diagnostics.validation import issue

# ============================================================================
# Tests
# ============================================================================


def test_normalize_marker_mode_variants() -> None:
    assert marker_contracts.normalize_marker_mode(True) == 'strict'
    assert marker_contracts.normalize_marker_mode(False) == 'off'
    assert marker_contracts.normalize_marker_mode('warn') == 'warn'
    assert marker_contracts.normalize_marker_mode('warning') == 'warn'
    assert marker_contracts.normalize_marker_mode('strict') == 'strict'
    assert marker_contracts.normalize_marker_mode('off') == 'off'
    assert marker_contracts.normalize_marker_mode('disabled') == 'off'
    with pytest.raises(ValueError):
        marker_contracts.normalize_marker_mode('unknown')
    with pytest.raises(ValueError):
        marker_contracts.normalize_marker_mode(123)


def test_format_dependency_issue_without_hint() -> None:
    issue_item = issue('Custom', code='CUSTOM')
    formatted = marker_contracts._format_dependency_issue(issue_item)
    assert 'Fix:' not in formatted

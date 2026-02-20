"""Tests for computation shared helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.computation._shared import _format_dependency_issue
from di_effect_core.computation._shared import _normalize_marker_mode
from di_effect_core.diagnostics.validation import issue

# ============================================================================
# Tests
# ============================================================================


def test_normalize_marker_mode_variants():
    assert _normalize_marker_mode(True) == 'strict'
    assert _normalize_marker_mode(False) == 'off'
    assert _normalize_marker_mode('warn') == 'warn'
    assert _normalize_marker_mode('warning') == 'warn'
    assert _normalize_marker_mode('strict') == 'strict'
    assert _normalize_marker_mode('off') == 'off'
    assert _normalize_marker_mode('disabled') == 'off'
    with pytest.raises(ValueError):
        _normalize_marker_mode('unknown')
    with pytest.raises(ValueError):
        _normalize_marker_mode(123)


def test_format_dependency_issue_without_hint():
    issue_item = issue('Custom', code='CUSTOM')
    formatted = _format_dependency_issue(issue_item)
    assert 'Fix:' not in formatted

"""Tests for reusable policy contract marker validation helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.contracts.validation.markers import (
    collect_required_marker_issues,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_required_marker_issues_scans_all_contents() -> None:
    assert collect_required_marker_issues('surface', ['alpha', 'beta marker'], ('marker',)) == []


def test_collect_required_marker_issues_reports_missing_marker() -> None:
    assert collect_required_marker_issues('surface', ['alpha'], ('marker',)) == [
        'surface missing marker: marker',
    ]

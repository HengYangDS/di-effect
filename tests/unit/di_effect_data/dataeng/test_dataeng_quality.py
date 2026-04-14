"""Tests for data quality checks."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.dataeng.checks import check_drift_ks
from di_effect_data.dataeng.checks import check_drift_psi
from di_effect_data.dataeng.checks import check_row_count
from di_effect_data.dataeng.checks import check_schema_columns
from di_effect_data.dataeng.checks import resolve_quality_checks
from di_effect_data.dataeng.quality.core import run_quality_checks

# ============================================================================
# Helpers
# ============================================================================


class _Frame:
    def __init__(self, columns):
        self.columns = columns


# ============================================================================
# Tests
# ============================================================================


def test_check_row_count_accepts_range():
    check = check_row_count(min_rows=2, max_rows=5)
    report = check.evaluate([1, 2, 3])
    assert not report.issues


def test_check_row_count_reports_failure():
    check = check_row_count(min_rows=3)
    report = check.evaluate([1])
    assert report.issues
    assert 'row_count' in report.issues[0].message


def test_check_schema_columns_mapping_and_frame():
    check = check_schema_columns(['a', 'b'])
    report_map = check.evaluate({'a': 1, 'b': 2})
    assert not report_map.issues

    report_frame = check.evaluate(_Frame(['a', 'b']))
    assert not report_frame.issues


def test_check_schema_columns_allows_extra_when_enabled():
    check = check_schema_columns(['a'], allow_extra=True)
    report = check.evaluate({'a': 1, 'b': 2})
    assert not report.issues


def test_check_drift_psi_and_ks():
    reference = [0, 1, 2, 3, 4]
    check_psi = check_drift_psi(reference, threshold=0.5, bins=5)
    check_ks = check_drift_ks(reference, threshold=0.9)
    report_psi = check_psi.evaluate([0, 1, 2, 3, 4])
    report_ks = check_ks.evaluate([0, 1, 2, 3, 4])
    assert not report_psi.issues
    assert not report_ks.issues


def test_resolve_quality_checks_validates_inputs():
    checks = resolve_quality_checks(['row_count'], params={'row_count': {'min_rows': 1}})
    assert len(checks) == 1
    with pytest.raises(ValueError, match='unknown quality check'):
        resolve_quality_checks(['missing'])
    with pytest.raises(ValueError, match='missing params'):
        resolve_quality_checks(['schema'])


def test_run_quality_checks_aggregates():
    checks = [
        check_row_count(min_rows=2),
        check_schema_columns(['a', 'b']),
    ]
    report = run_quality_checks({'a': 1}, checks)
    assert len(report.issues) == 2

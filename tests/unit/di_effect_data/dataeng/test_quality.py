"""Tests for di_effect_data.dataeng.quality."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.dataeng.quality.core import DataQualityCheck
from di_effect_data.dataeng.quality.core import run_quality_checks

# ============================================================================
# Tests
# ============================================================================


def test_quality_check_success():
    check = DataQualityCheck(
        name='positive', predicate=lambda value: value > 0, message='must be positive'
    )
    report = check.evaluate(1)
    assert report.ok is True


def test_quality_check_failure():
    check = DataQualityCheck(
        name='positive', predicate=lambda value: value > 0, message='must be positive'
    )
    report = check.evaluate(0)
    assert report.ok is False
    assert report.issues[0].key == 'positive'


def test_quality_check_exception():
    def bad(_value):
        raise ValueError('boom')

    check = DataQualityCheck(name='explode', predicate=bad, message='unused')
    report = check.evaluate(1)
    assert report.ok is False
    assert report.issues[0].message == 'boom'


def test_run_quality_checks_merges():
    checks = [
        DataQualityCheck(name='a', predicate=lambda value: value > 0, message='a'),
        DataQualityCheck(name='b', predicate=lambda value: value < 0, message='b'),
    ]
    report = run_quality_checks(1, checks)
    assert report.ok is False
    assert [issue.key for issue in report.issues] == ['b']

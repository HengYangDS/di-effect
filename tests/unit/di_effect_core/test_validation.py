"""Tests for validation helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.diagnostics.validation import report
from di_effect_core.diagnostics.validation import validate
from di_effect_core.diagnostics.validation import validate_all
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Tests
# ============================================================================


def test_issue_and_report_helpers():
    item = issue('bad', code='E1', path=['a'], meta={'x': 1}, level='warn', key='k')
    assert isinstance(item, ValidationIssue)
    assert item.to_dict()['code'] == 'E1'

    rep = report(item)
    assert isinstance(rep, ValidationReport)
    assert rep.ok is False
    assert rep.to_dict()['issues'][0]['message'] == 'bad'


def test_validation_report_merge_and_ok():
    item1 = issue('a')
    item2 = issue('b')
    rep1 = report(item1)
    rep2 = report(item2)
    merged = rep1.merge(rep2)
    assert merged.ok is False
    assert len(merged.issues) == 2


def test_validate_helpers():
    item = issue('boom')
    ok = validate(True, item)
    bad = validate(False, item)
    assert isinstance(ok, Success)
    assert isinstance(bad, Failure)


def test_validate_all_collects_failures():
    item1 = issue('a')
    item2 = issue('b')
    rep = validate_all([(True, item1), (False, item2)])
    assert isinstance(rep, ValidationReport)
    assert rep.ok is False
    assert len(rep.issues) == 1

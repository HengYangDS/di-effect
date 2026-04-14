"""Tests for core validation primitives."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_core.diagnostics.validation as core_module
from di_effect_stdlib.validators.decorators import validated

# ============================================================================
# Tests
# ============================================================================


def test_issue_and_report_roundtrip():
    item = core_module.issue('bad value', code='VAL_BAD', path=['field'], meta={'x': 1})
    report = core_module.report(item)
    assert report.ok is False
    payload = report.to_dict()
    assert payload['issues'][0]['code'] == 'VAL_BAD'
    assert payload['issues'][0]['path'] == ['field']
    assert payload['issues'][0]['level'] is None
    assert payload['issues'][0]['key'] is None


def test_validate_and_validate_all():
    issue = core_module.issue('nope')
    success = core_module.validate(True, issue)
    failure = core_module.validate(False, issue)
    assert success.is_success()
    assert failure.is_failure()
    assert failure.error.issues[0].message == 'nope'

    report = core_module.validate_all(
        [
            (True, core_module.issue('x')),
            (False, core_module.issue('y')),
        ]
    )
    assert report.ok is False
    assert report.issues[0].message == 'y'


def test_report_merge():
    r1 = core_module.report(core_module.issue('a'))
    r2 = core_module.report(core_module.issue('b'))
    merged = r1.merge(r2)
    assert len(merged.issues) == 2


def test_validated_decorator_sync():
    def validator(value):
        if value == 1:
            return core_module.report()
        return core_module.report(core_module.issue('bad'))

    @validated(validator)
    def get_value():
        return 1

    result = get_value()
    assert result.is_success()

    @validated(validator)
    def get_other():
        return 2

    failure = get_other()
    assert failure.is_failure()
    assert failure.error.issues[0].message == 'bad'


@pytest.mark.asyncio
async def test_validated_decorator_async():
    def validator(value):
        return (
            core_module.report() if value == 'ok' else core_module.report(core_module.issue('bad'))
        )

    @validated(validator)
    async def get_value():
        return 'ok'

    result = await get_value()
    assert result.is_success()


@pytest.mark.asyncio
async def test_validated_decorator_async_failure():
    def validator(value):
        return (
            core_module.report(core_module.issue('bad')) if value != 'ok' else core_module.report()
        )

    @validated(validator)
    async def get_value():
        return 'nope'

    result = await get_value()
    assert result.is_failure()

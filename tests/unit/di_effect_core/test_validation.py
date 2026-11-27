"""Tests for validation helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from di_effect_core.diagnostics.validation import report
from di_effect_core.diagnostics.validation import validate
from di_effect_core.diagnostics.validation import validate_all
from di_effect_core.diagnostics.validation import validated
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Tests
# ============================================================================


def test_issue_and_report_helpers() -> None:
    item = issue("bad", code="E1", path=["a"], meta={"x": 1}, level="warn", key="k")
    assert isinstance(item, ValidationIssue)
    assert item.to_dict()["code"] == "E1"

    rep = report(item)
    assert isinstance(rep, ValidationReport)
    assert rep.ok is False
    assert rep.to_dict()["issues"][0]["message"] == "bad"


def test_validation_report_merge_and_ok() -> None:
    item1 = issue("a")
    item2 = issue("b")
    rep1 = report(item1)
    rep2 = report(item2)
    merged = rep1.merge(rep2)
    assert merged.ok is False
    assert len(merged.issues) == 2


def test_validate_helpers() -> None:
    item = issue("boom")
    ok = validate(True, item)
    bad = validate(False, item)
    assert isinstance(ok, Success)
    assert isinstance(bad, Failure)


def test_validate_all_collects_failures() -> None:
    item1 = issue("a")
    item2 = issue("b")
    rep = validate_all([(True, item1), (False, item2)])
    assert isinstance(rep, ValidationReport)
    assert rep.ok is False
    assert len(rep.issues) == 1


def test_validated_decorator_sync() -> None:
    def validator(value: int) -> ValidationReport:
        if value == 1:
            return report()
        return report(issue("bad"))

    @validated(validator)
    def get_value() -> int:
        return 1

    result = get_value()
    assert result.is_success()

    @validated(validator)
    def get_other() -> int:
        return 2

    failure = get_other()
    assert failure.is_failure()
    assert failure.error.issues[0].message == "bad"


@pytest.mark.asyncio
async def test_validated_decorator_async() -> None:
    def validator(value: str) -> ValidationReport:
        if value == "ok":
            return report()
        return report(issue("bad"))

    @validated(validator)
    async def get_value() -> str:
        return "ok"

    result = await get_value()
    assert result.is_success()


@pytest.mark.asyncio
async def test_validated_decorator_async_failure() -> None:
    def validator(value: str) -> ValidationReport:
        if value == "ok":
            return report()
        return report(issue("bad"))

    @validated(validator)
    async def get_value() -> str:
        return "nope"

    result = await get_value()
    assert result.is_failure()

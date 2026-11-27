"""Tests for di_effect_data.quality.engines."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

from di_effect_data.quality.engines import run_great_expectations_checks
from tests._namespace import TestNamespace

# ============================================================================
# Fakes
# ============================================================================


class FakePandas:
    class DataFrame(list):
        pass


# ============================================================================
# Private Helpers
# ============================================================================


def _report_codes(report: object) -> object:
    """Return report codes."""
    return {issue.code for issue in report.issues}


# ============================================================================
# Tests
# ============================================================================


def test_run_great_expectations_checks_handles_failures() -> None:
    class FakeDataset:
        def __init__(self, df: object) -> None:
            self.df = df

        def expect_pass(self, **_kwargs: object) -> object:
            return {"success": True}

        def expect_fail(self, **_kwargs: object) -> object:
            return {"success": False, "result": {"note": "bad"}}

        def expect_raise(self, **_kwargs: object) -> NoReturn:
            raise RuntimeError("boom")

    class FakeGE:
        @staticmethod
        def from_pandas(df: object) -> object:
            return FakeDataset(df)

    expectations = [
        {},
        {"expectation_type": "expect_missing"},
        {"expectation_type": "expect_raise"},
        {"expectation_type": "expect_fail"},
        {"expectation_type": "expect_pass"},
    ]
    report = run_great_expectations_checks(
        [{"value": 1}],
        expectations,
        ge_module=FakeGE,
        pandas_module=FakePandas,
    )

    codes = _report_codes(report)
    assert "ge.missing" in codes
    assert "ge.unknown" in codes
    assert "ge.error" in codes
    assert "ge.fail" in codes


def test_run_great_expectations_checks_dataset_module() -> None:
    class FakeDataset:
        def __init__(self, df: object) -> None:
            self.df = df

        def expect_true(self) -> bool:
            return True

    dataset_module = TestNamespace(PandasDataset=FakeDataset)
    fake_ge = TestNamespace(dataset=dataset_module)
    report = run_great_expectations_checks(
        [{"value": 1}],
        [{"expectation_type": "expect_true"}],
        ge_module=fake_ge,
        pandas_module=FakePandas,
    )
    assert report.ok is True

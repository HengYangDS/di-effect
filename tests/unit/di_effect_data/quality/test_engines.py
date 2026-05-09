"""Tests for di_effect_data.quality.engines."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

from di_effect_data.quality.engines import run_great_expectations_checks
from di_effect_data.quality.engines import run_soda_checks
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
            return {'success': True}

        def expect_fail(self, **_kwargs: object) -> object:
            return {'success': False, 'result': {'note': 'bad'}}

        def expect_raise(self, **_kwargs: object) -> NoReturn:
            raise RuntimeError('boom')

    class FakeGE:
        @staticmethod
        def from_pandas(df: object) -> object:
            return FakeDataset(df)

    expectations = [
        {},
        {'expectation_type': 'expect_missing'},
        {'expectation_type': 'expect_raise'},
        {'expectation_type': 'expect_fail'},
        {'expectation_type': 'expect_pass'},
    ]
    report = run_great_expectations_checks(
        [{'value': 1}],
        expectations,
        ge_module=FakeGE,
        pandas_module=FakePandas,
    )

    codes = _report_codes(report)
    assert 'ge.missing' in codes
    assert 'ge.unknown' in codes
    assert 'ge.error' in codes
    assert 'ge.fail' in codes


def test_run_great_expectations_checks_dataset_module() -> None:
    class FakeDataset:
        def __init__(self, df: object) -> None:
            self.df = df

        def expect_true(self) -> bool:
            return True

    dataset_module = TestNamespace(PandasDataset=FakeDataset)
    fake_ge = TestNamespace(dataset=dataset_module)
    report = run_great_expectations_checks(
        [{'value': 1}],
        [{'expectation_type': 'expect_true'}],
        ge_module=fake_ge,
        pandas_module=FakePandas,
    )
    assert report.ok is True


def test_run_soda_checks_fail_and_error_paths() -> None:
    class FakeScan:
        def __init__(self) -> None:
            self.data_source = None
            self.df_added = False
            self.yaml = None

        def set_data_source_name(self, name: object) -> None:
            self.data_source = name

        def add_pandas_dataframe(
            self, dataset_name: object, df: object, data_source_name: object = None
        ) -> None:
            self.df_added = True
            self.dataset_name = dataset_name
            self.data_source_name = data_source_name

        def add_sodacl_yaml_str(self, yaml_text: object) -> None:
            self.yaml = yaml_text

        def execute(self) -> None:
            return None

        def get_scan_results(self) -> object:
            return {'checks': [{'outcome': 'pass'}, {'outcome': 'fail'}]}

    fake_soda = TestNamespace(Scan=FakeScan)
    report = run_soda_checks(
        [{'value': 1}],
        ['checks for dataset', 'fail when invalid'],
        soda_module=fake_soda,
        pandas_module=FakePandas,
        dataset_name='demo',
    )
    assert report.ok is False
    assert _report_codes(report) == {'soda.fail'}

    class ErrorScan(FakeScan):
        def get_scan_results(self) -> object:
            return {'hasErrors': True}

    error_soda = TestNamespace(Scan=ErrorScan)
    report = run_soda_checks(
        [{'value': 1}],
        'checks for dataset',
        soda_module=error_soda,
        pandas_module=FakePandas,
    )
    assert _report_codes(report) == {'soda.error'}


def test_run_soda_checks_missing_hooks() -> None:
    class NoAddScan:
        def execute(self) -> None:
            return None

    with pytest.raises(AttributeError):
        run_soda_checks(
            [{'value': 1}],
            'checks',
            soda_module=TestNamespace(Scan=NoAddScan),
            pandas_module=FakePandas,
        )

    class NoYamlScan:
        def add_dataframe(self, *_args: object, **_kwargs: object) -> None:
            return None

        def execute(self) -> None:
            return None

    with pytest.raises(AttributeError):
        run_soda_checks(
            [{'value': 1}],
            'checks',
            soda_module=TestNamespace(Scan=NoYamlScan),
            pandas_module=FakePandas,
        )

    with pytest.raises(TypeError):
        run_soda_checks(
            [{'value': 1}],
            object(),
            soda_module=TestNamespace(Scan=NoYamlScan),
            pandas_module=FakePandas,
        )

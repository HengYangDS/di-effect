"""Tests for di_effect_data.dataeng.quality.engines."""

# ============================================================================
# Imports
# ============================================================================

import types

import pytest

from di_effect_data.dataeng.quality.engines import run_great_expectations_checks
from di_effect_data.dataeng.quality.engines import run_soda_checks

# ============================================================================
# Helpers
# ============================================================================


class FakePandas:
    class DataFrame(list):
        pass


def _report_codes(report):
    """Return report codes."""
    return {issue.code for issue in report.issues}


# ============================================================================
# Tests
# ============================================================================


def test_run_great_expectations_checks_handles_failures():
    class FakeDataset:
        def __init__(self, df):
            self.df = df

        def expect_pass(self, **_kwargs):
            return {'success': True}

        def expect_fail(self, **_kwargs):
            return {'success': False, 'result': {'note': 'bad'}}

        def expect_raise(self, **_kwargs):
            raise RuntimeError('boom')

    class FakeGE:
        @staticmethod
        def from_pandas(df):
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


def test_run_great_expectations_checks_dataset_module():
    class FakeDataset:
        def __init__(self, df):
            self.df = df

        def expect_true(self):
            return True

    dataset_module = types.SimpleNamespace(PandasDataset=FakeDataset)
    fake_ge = types.SimpleNamespace(dataset=dataset_module)
    report = run_great_expectations_checks(
        [{'value': 1}],
        [{'expectation_type': 'expect_true'}],
        ge_module=fake_ge,
        pandas_module=FakePandas,
    )
    assert report.ok is True


def test_run_soda_checks_fail_and_error_paths():
    class FakeScan:
        def __init__(self):
            self.data_source = None
            self.df_added = False
            self.yaml = None

        def set_data_source_name(self, name):
            self.data_source = name

        def add_pandas_dataframe(self, dataset_name, df, data_source_name=None):
            self.df_added = True
            self.dataset_name = dataset_name
            self.data_source_name = data_source_name

        def add_sodacl_yaml_str(self, yaml_text):
            self.yaml = yaml_text

        def execute(self):
            return None

        def get_scan_results(self):
            return {'checks': [{'outcome': 'pass'}, {'outcome': 'fail'}]}

    fake_soda = types.SimpleNamespace(Scan=FakeScan)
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
        def get_scan_results(self):
            return {'hasErrors': True}

    error_soda = types.SimpleNamespace(Scan=ErrorScan)
    report = run_soda_checks(
        [{'value': 1}],
        'checks for dataset',
        soda_module=error_soda,
        pandas_module=FakePandas,
    )
    assert _report_codes(report) == {'soda.error'}


def test_run_soda_checks_missing_hooks():
    class NoAddScan:
        def execute(self):
            return None

    with pytest.raises(AttributeError):
        run_soda_checks(
            [{'value': 1}],
            'checks',
            soda_module=types.SimpleNamespace(Scan=NoAddScan),
            pandas_module=FakePandas,
        )

    class NoYamlScan:
        def add_dataframe(self, *_args, **_kwargs):
            return None

        def execute(self):
            return None

    with pytest.raises(AttributeError):
        run_soda_checks(
            [{'value': 1}],
            'checks',
            soda_module=types.SimpleNamespace(Scan=NoYamlScan),
            pandas_module=FakePandas,
        )

    with pytest.raises(TypeError):
        run_soda_checks(
            [{'value': 1}],
            object(),
            soda_module=types.SimpleNamespace(Scan=NoYamlScan),
            pandas_module=FakePandas,
        )

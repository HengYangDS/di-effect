"""Tests for default test-suite report environment helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.tests.suite.artifacts.reporting import configure_test_report
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_configure_test_report_leaves_pytest_cov_as_coverage_owner(tmp_path: Path) -> None:
    env = {'COVERAGE_PROCESS_START': str(tmp_path / 'pyproject.toml')}

    report_dir = configure_test_report(
        TestNamespace(no_report=False, report_dir=None, report_name=None, no_coverage=False),
        env,
        tmp_path,
    )

    assert report_dir == tmp_path / 'var' / 'reports' / 'tests'
    assert env['COVERAGE_FILE'] == str(report_dir / '.coverage')
    assert 'COVERAGE_PROCESS_START' not in env


def test_configure_test_report_removes_coverage_process_start_without_coverage(
    tmp_path: Path,
) -> None:
    env = {'COVERAGE_PROCESS_START': str(tmp_path / 'pyproject.toml')}

    configure_test_report(
        TestNamespace(no_report=False, report_dir=None, report_name=None, no_coverage=True),
        env,
        tmp_path,
    )

    assert 'COVERAGE_FILE' not in env
    assert 'COVERAGE_PROCESS_START' not in env

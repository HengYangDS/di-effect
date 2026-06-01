"""Tests for dependency consistency CLI behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.consistency as module
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_when_dependency_state_is_clean(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_dependency_state', lambda _root: (2, {}, {}, {}, [], []))

    exit_code = module._run_dependency_consistency_check(object())  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Dependency consistency passed.']


def test_run_emits_structured_failure_for_dependency_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    seen = {
        ('requests', None): {
            '>=2.0': [('di-effect-a', 'requests>=2.0')],
            '>=3.0': [('di-effect-b', 'requests>=3.0')],
        }
    }
    marker_usage = {
        'urllib3': {
            'di-effect-a': {None},
            'di-effect-b': {'python_version >= "3.12"'},
        }
    }
    group_marker_usage = {
        'click': {
            'di-effect-cli': {
                'dependencies': {None},
                'extra:dev': {'python_version >= "3.12"'},
            }
        }
    }
    invalid_requirements = ['di-effect-a: not a requirement @@@']
    missing_min_versions = ['di-effect-b: cyclopts']

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_collect_dependency_state',
        lambda _root: (
            2,
            seen,
            marker_usage,
            group_marker_usage,
            invalid_requirements,
            missing_min_versions,
        ),
    )
    expected_sections = module._failure_report_sections(  # noqa: SLF001
        package_count=2,
        conflicts=seen,
        marker_mismatches=module._find_marker_mismatches(marker_usage),  # noqa: SLF001
        group_marker_mismatches=module._find_group_marker_mismatches(  # noqa: SLF001
            group_marker_usage
        ),
        invalid_requirements=invalid_requirements,
        missing_min_versions=missing_min_versions,
    )

    exit_code = module._run_dependency_consistency_check(object())  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            render_report_payload('Dependency consistency', expected_sections),
            {
                'level': 'error',
                'report_type': 'dependency_consistency',
                'report_title': 'Dependency consistency',
                'report_sections': expected_sections,
            },
        )
    ]


def test_run_emits_metadata_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_collect_dependency_state',
        lambda _root: (_ for _ in ()).throw(ValueError('invalid package metadata')),
    )

    exit_code = module._run_dependency_consistency_check(object())  # noqa: SLF001

    assert exit_code == module.PACKAGE_METADATA_ERROR_EXIT_CODE
    assert messages == ['Dependency consistency error: invalid package metadata.']

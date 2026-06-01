"""Tests for dependency floor CLI behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.floor as module
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_run_skips_when_no_requirements_files_exist(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run_dependency_floor_scan(object())  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Dependency floor skipped: no requirement files found.']


def test_run_emits_success_for_clean_requirements_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    (tmp_path / 'requirements.txt').write_text('requests>=2.31.0\n', encoding='utf-8')

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run_dependency_floor_scan(object())  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Dependency floor passed: validated 1 requirement file(s).']


def test_run_emits_structured_failure_for_requirement_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    (tmp_path / 'requirements.txt').write_text(
        '\n'.join(
            [
                '# ignored',
                'requests>=2.31.0',
                'cyclopts',
                'not a requirement @@@',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    invalid_requirements = ['requirements.txt: not a requirement @@@']
    missing_min_versions = ['requirements.txt: cyclopts']
    expected_sections = module._failure_report_sections(  # noqa: SLF001
        files_scanned=1,
        invalid_requirements=invalid_requirements,
        missing_min_versions=missing_min_versions,
    )

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run_dependency_floor_scan(object())  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            render_report_payload('Dependency floor', expected_sections),
            {
                'level': 'error',
                'report_type': 'dependency_floor',
                'report_title': 'Dependency floor',
                'report_sections': expected_sections,
            },
        )
    ]


def test_requirement_file_discovery_excludes_lock_files(tmp_path: Path) -> None:
    requirements = tmp_path / 'requirements.txt'
    lock_file = tmp_path / 'requirements-dev.lock'
    requirements.write_text('requests>=2.31.0\n', encoding='utf-8')
    lock_file.write_text('bad lock entry\n', encoding='utf-8')

    discovered = module._iter_requirement_files(tmp_path)  # noqa: SLF001

    assert discovered == [requirements]

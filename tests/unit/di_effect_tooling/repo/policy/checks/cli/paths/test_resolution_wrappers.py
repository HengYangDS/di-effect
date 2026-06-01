"""Tests for path-resolution wrapper CLI behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest
from attrs import evolve

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.paths.resolution_wrappers as module
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports

# ============================================================================
# Private Helpers
# ============================================================================


def _patch_check(
    monkeypatch: pytest.MonkeyPatch,
    root: Path,
    issues: tuple[str, ...] = (),
) -> None:
    monkeypatch.setattr(
        module,
        '_CHECK',
        evolve(
            module._CHECK,
            collect_issues=lambda _root: list(issues),
            resolve_root=lambda: root,
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_for_clean_path_resolution_wrappers(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    _patch_check(monkeypatch, tmp_path)

    exit_code = module._run_path_resolution_wrapper_check(object())  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Path-resolution wrappers passed.']


def test_run_emits_failure_for_path_resolution_wrapper_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    issues = ('packages/demo.py:9: redundant wrapper around canonical path resolver',)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    _patch_check(monkeypatch, tmp_path, issues)

    exit_code = module._run_path_resolution_wrapper_check(object())  # noqa: SLF001

    assert exit_code == 1
    assert_failure_report(
        reports,
        SimpleNamespace(main=module._CHECK),
        list(issues),
        hint=module.CHECK_HINT,
        require_sections=True,
    )

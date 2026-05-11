"""Tests for the semantic naming CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.naming.semantic as module
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_usage_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report_for_semantic_naming_violations(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    issues = [
        'policy exception drift',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/planning02-helper.py: forbidden unstable token "planning02" in file name',
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'validate_semantic_naming_exception_inventory',
        lambda root: ['policy exception drift'],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_resolve_targets',
        lambda *_args, **_kwargs: (
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/planning02-helper.py',
            ),
            None,
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_semantic_naming_issues',
        lambda root, *, targets, allow_exceptions=True: [  # noqa: ARG005
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/planning02-helper.py: forbidden unstable token "planning02" in file name'
        ],
    )  # noqa: SLF001

    exit_code = module.main([])

    assert exit_code == 1
    assert_failure_report(reports, module, issues, require_sections=True)


def test_main_emits_success_when_no_semantic_naming_violations_exist(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'validate_semantic_naming_exception_inventory',
        lambda root: [],  # noqa: ARG005
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_resolve_targets',
        lambda *_args, **_kwargs: ((), None),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'collect_semantic_naming_issues',
        lambda root, *, targets, allow_exceptions=True: [],  # noqa: ARG005
    )  # noqa: SLF001

    exit_code = module.main([])

    assert exit_code == 0
    assert messages == ['Semantic naming passed.']


def test_main_returns_zero_on_help_without_running_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(
        module,
        'validate_semantic_naming_exception_inventory',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError),
    )

    assert module.main(['--help']) == 0
    assert_usage_report(reports, module)

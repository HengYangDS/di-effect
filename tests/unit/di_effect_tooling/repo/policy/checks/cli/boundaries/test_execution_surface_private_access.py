"""Tests for the execution-surface private-access CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.boundaries.execution.surface_private_access as module
from di_effect_compat.runtime.attrs import evolve
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_main_scopes_to_requested_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    reports = capture_reports(monkeypatch)
    issues = [
        (
            'forbidden_private_access:packages/di-effect-tooling/src/di_effect_tooling/repo/'
            'commands/alpha/__main__.py|di_effect_tooling.repo.commands.beta._internal'
        )
    ]
    observed = {}

    def _collect(root: Path, requested_paths: object = None) -> object:  # noqa: ANN001
        observed['root'] = root
        observed['requested_paths'] = requested_paths
        return issues

    patched_check = evolve(module.CLI_CHECK, resolve_root=lambda: tmp_path)
    monkeypatch.setattr(module, 'CLI_CHECK', patched_check)
    monkeypatch.setattr(module, 'main', patched_check)
    monkeypatch.setattr(
        module,
        'collect_execution_surface_private_access_issues',
        _collect,
    )  # noqa: SLF001

    exit_code = module.main(
        ['packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py']
    )

    assert exit_code == 1
    assert observed == {
        'root': tmp_path,
        'requested_paths': (
            Path(
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py'
            ),
        ),
    }
    assert_failure_report(reports, module, issues)

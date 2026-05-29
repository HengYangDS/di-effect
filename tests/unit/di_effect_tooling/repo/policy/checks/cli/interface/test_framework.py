"""Tests for the CLI framework check."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.interface.framework as module
import di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy as framework_policy
import di_effect_tooling.repo.policy.checks.surfaces.cli.framework as inspection_module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports
from tests._policy_check_cli_reporting_support import patch_fingerprint_cache_hit

# ============================================================================
# Tests
# ============================================================================


def test_path_matches_prefix_accepts_exact_and_nested() -> None:
    prefix = 'packages/di-effect-cli'

    assert inspection_module._path_matches_prefix(prefix, prefix)  # noqa: SLF001
    assert inspection_module._path_matches_prefix('packages/di-effect-cli/doctor.py', prefix)  # noqa: SLF001
    assert not inspection_module._path_matches_prefix(  # noqa: SLF001
        'packages/di-effect-cli-extra/doctor.py',
        prefix,
    )


def test_cli_framework_decision_keeps_cyclopts_as_benchmark_candidate() -> None:
    assert framework_policy.CLI_FRAMEWORK_ACTIVE_FRAMEWORK == 'typer'
    assert framework_policy.CLI_FRAMEWORK_ACTIVE_ADAPTER == (
        'di_effect_tooling.cli.runtime_support.entrypoint'
    )
    assert framework_policy.CLI_FRAMEWORK_CANDIDATE_FRAMEWORK == 'cyclopts'
    assert framework_policy.CLI_FRAMEWORK_CANDIDATE_STATUS == 'benchmark-required'
    assert any(
        'command registry inventory parity' in item
        for item in framework_policy.CLI_FRAMEWORK_MIGRATION_REQUIRES
    )


def test_collect_file_violations_flags_direct_click_import_in_enforced_prefix(
    tmp_path: Path,
) -> None:
    root = tmp_path
    target = root / 'packages' / 'di-effect-cli' / 'doctor.py'
    write_text_fixture(target, 'import click\n')

    violations = inspection_module._collect_file_violations(root, [target])  # noqa: SLF001

    assert violations == [
        ('packages/di-effect-cli/doctor.py', 1, 'direct click import: import click')
    ]


def test_collect_file_violations_allows_click_import_outside_enforced_prefix(
    tmp_path: Path,
) -> None:
    root = tmp_path
    target = root / 'packages' / 'di-effect-tooling' / 'runtime.py'
    write_text_fixture(target, 'import click\n')

    violations = inspection_module._collect_file_violations(root, [target])  # noqa: SLF001

    assert violations == []


def test_run_emits_cache_skip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = patch_fingerprint_cache_hit(monkeypatch, module)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run_cli_framework_import_check(TestNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI framework skipped: cache hit.']


def test_run_emits_failure_report_for_framework_violations(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_cli_framework_violations',
        lambda _root, _pathspecs: (
            ('packages/di-effect-cli/doctor.py', 7, 'direct click import: import click'),
        ),
    )
    monkeypatch.setattr(module, 'compute_cli_framework_fingerprint', lambda _root, _paths: 'abc')

    exit_code = module._run_cli_framework_import_check(TestNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        ['packages/di-effect-cli/doctor.py:7: direct click import: import click'],
        require_sections=True,
    )


def test_run_emits_success_when_framework_usage_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'collect_cli_framework_violations', lambda _root, _pathspecs: ())
    monkeypatch.setattr(module, 'compute_cli_framework_fingerprint', lambda _root, _paths: 'abc')

    exit_code = module._run_cli_framework_import_check(TestNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI framework passed.']

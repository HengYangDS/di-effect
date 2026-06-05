"""Tests for changed-scope test runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.tests.changed.runtime as module
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

HOOK_RUNTIME_REEXEC_ENV = 'DI_EFFECT_HOOK_RUNTIME_REEXEC'

# ============================================================================
# Tests
# ============================================================================


def test_changed_run_tests_disables_repo_wide_coverage_fail_by_default() -> None:
    overrides = module._changed_run_tests_overrides(  # noqa: SLF001
        TestNamespace(no_cov_fail=False, cov_fail_under=None)
    )

    assert overrides == {'no_cov_fail': True}


def test_changed_run_tests_keeps_explicit_coverage_threshold_enforced() -> None:
    overrides = module._changed_run_tests_overrides(  # noqa: SLF001
        TestNamespace(no_cov_fail=False, cov_fail_under=95.0)
    )

    assert overrides == {'no_cov_fail': False}


def test_changed_run_tests_honors_explicit_no_cov_fail() -> None:
    overrides = module._changed_run_tests_overrides(  # noqa: SLF001
        TestNamespace(no_cov_fail=True, cov_fail_under=95.0)
    )

    assert overrides == {'no_cov_fail': True}


def test_changed_test_env_strips_hook_runtime_reexec_marker(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv(HOOK_RUNTIME_REEXEC_ENV, '1')

    env = module._build_test_env(root=tmp_path, selected=())  # noqa: SLF001

    assert HOOK_RUNTIME_REEXEC_ENV not in env


def test_run_changed_tests_uses_test_run_basetemp_isolation(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, list[str]] = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.EvidenceSession,
        'from_args',
        lambda **_: TestNamespace(evidence_dir=None, emit=lambda _message: None),
    )
    monkeypatch.setattr(module, 'finalize_evidence_run', lambda *_, **__: None)
    monkeypatch.setattr(
        module,
        '_resolve_execution_scope',
        lambda _root, _args: ([tmp_path / 'package.py'], 'base', 'head'),
    )
    monkeypatch.setattr(
        module.changed_selection,
        '_collect_tests',
        lambda *_args: [Path('tests/unit/demo/test_runtime.py')],
    )
    monkeypatch.setattr(
        module,
        'build_required_command_plane_tool_command',
        lambda *_args, **_kwargs: ['di-effect', 'test', 'run'],
    )
    monkeypatch.setattr(module, '_build_test_env', lambda **_kwargs: {})
    monkeypatch.setattr(module, 'make_evidence_execute', lambda _evidence: None)

    def fake_run_labeled_command(
        _label: str,
        command: list[str],
        **_kwargs: object,
    ) -> int:
        captured['command'] = command
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', fake_run_labeled_command)

    exit_code = module._run_changed_tests(  # noqa: SLF001
        TestNamespace(
            include_integration=False,
            include_e2e=False,
            pytest_args=None,
            fallback='unit',
            print_only=False,
            no_cov_fail=False,
            cov_fail_under=None,
        ),
        [],
    )

    assert exit_code == 0
    assert '--basetemp' not in captured['command']
    assert 'var/tmp/pytest' not in captured['command']

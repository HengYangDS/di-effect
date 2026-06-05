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

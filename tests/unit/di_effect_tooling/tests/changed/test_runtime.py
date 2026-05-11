"""Tests for changed-scope test runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.tests.changed.runtime as module
from tests._namespace import TestNamespace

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

"""Tests for test-runner CLI argument helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.tests.run_args as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_append_run_tests_args_preserves_kernel_convergence_close_first_flag() -> None:
    run_args = []

    module.append_run_tests_args(
        run_args,
        TestNamespace(
            no_env_file=False,
            skip_registry_sync=False,
            verbose_output=False,
            fast=False,
            kernel_convergence_close_first=True,
            no_coverage=False,
            no_cov_fail=False,
            no_report=False,
            env_file=None,
            report_dir=None,
            report_name=None,
            cov_fail_under=None,
            cov_epsilon=None,
            workers=None,
            maxfail=None,
            durations=None,
            allure=False,
            allure_results_dir=None,
            allure_report_dir=None,
            allure_single_file=False,
            pytest_args=None,
        ),
    )

    assert run_args == ['--kernel-convergence-close-first']

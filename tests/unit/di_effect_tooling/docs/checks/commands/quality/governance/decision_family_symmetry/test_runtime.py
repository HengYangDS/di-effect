"""Tests for the decision-family-symmetry check command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.checks.commands.quality as module
from tests._command_kernel_contract_assertions import assert_main_delegates_to_run_app
from tests._command_kernel_contract_assertions import assert_run_passes_explicit_runner
from tests._command_kernel_contract_assertions import assert_run_prepares_cli_args_before_dispatch

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ATTR = '_decision_family_symmetry'

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={},
        expected_fields={},
        dispatch_attr='decision_family_symmetry_validation.run',
    )


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={},
        expected_fields={},
        runner_attr='decision_family_symmetry_validation.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

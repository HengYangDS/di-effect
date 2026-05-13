"""Tests for the decision-update command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.checks.commands.quality as module
from tests._tooling_command_kernel_support import assert_main_delegates_to_run_app
from tests._tooling_command_kernel_support import assert_run_passes_explicit_runner
from tests._tooling_command_kernel_support import assert_run_prepares_cli_args_before_dispatch

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ATTR = '_decision_update'
RUN_KWARGS = {
    'record_id': 'ADR-041',
    'version': '1.3',
    'change_date': '2026-05-13',
    'review_date': '2026-05-13',
    'change_class': 'Mechanized',
    'authority_delta': 'Automated metadata update.',
    'evidence': 'unit test',
    'refresh_derived': False,
}

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs=RUN_KWARGS,
        expected_fields=RUN_KWARGS,
        dispatch_attr='decision_update_command.run',
    )


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs=RUN_KWARGS,
        expected_fields=RUN_KWARGS,
        runner_attr='decision_update_command.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

"""Tests for the decision update authoring command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.decisions.command as module
from tests._tooling_command_kernel_support import assert_main_delegates_to_run_app
from tests._tooling_command_kernel_support import assert_run_passes_explicit_runner
from tests._tooling_command_kernel_support import assert_run_prepares_cli_args_before_dispatch

# ============================================================================
# Test Data
# ============================================================================

UPDATE_COMMAND_ATTR = '_update'
REFRESH_COMMAND_ATTR = '_refresh'
UPDATE_RUN_KWARGS = {
    'record_id': 'ADR-041',
    'from_version': '1.2',
    'version': '1.3',
    'change_date': '2026-05-13',
    'review_date': '2026-05-13',
    'change_class': 'Mechanized',
    'authority_delta': 'Mechanized decision update authoring safety.',
    'evidence': 'openspec/changes/archive/2026-05-13-harden-decision-update-authoring-safety/',
    'refresh_derived': False,
    'dry_run': False,
}
CREATE_COMMAND_ATTR = '_create'
CREATE_RUN_KWARGS = {
    'kind': 'ADR',
    'title': 'Decision Creation Flow',
    'slug': 'decision-creation-flow',
    'record_id': 'ADR-042',
    'decision_date': '2026-05-14',
    'review_date': '2026-05-14',
    'owner': 'architecture-committee',
    'summary': 'Decision creation flow.',
    'scope': 'Architecture boundary',
    'decision_makers': 'Architecture Committee | Repository Steward',
    'priority': 'P1',
    'authority_delta': 'Initial accepted decision-creation ruling.',
    'refresh_derived': False,
    'dry_run': False,
}

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=UPDATE_COMMAND_ATTR,
        run_kwargs=UPDATE_RUN_KWARGS,
        expected_fields=UPDATE_RUN_KWARGS,
        dispatch_attr='decision_update_command.run',
    )


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=UPDATE_COMMAND_ATTR,
        run_kwargs=UPDATE_RUN_KWARGS,
        expected_fields=UPDATE_RUN_KWARGS,
        runner_attr='decision_update_command.run',
    )


def test_refresh_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=REFRESH_COMMAND_ATTR,
        run_kwargs={'update_derived': False},
        expected_fields={'update_derived': False},
        dispatch_attr='decision_refresh_command.run',
    )


def test_refresh_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=REFRESH_COMMAND_ATTR,
        run_kwargs={'update_derived': True},
        expected_fields={'update_derived': True},
        runner_attr='decision_refresh_command.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_create_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=CREATE_COMMAND_ATTR,
        run_kwargs=CREATE_RUN_KWARGS,
        expected_fields=CREATE_RUN_KWARGS,
        dispatch_attr='decision_create_command.run',
    )


def test_create_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=CREATE_COMMAND_ATTR,
        run_kwargs=CREATE_RUN_KWARGS,
        expected_fields=CREATE_RUN_KWARGS,
        runner_attr='decision_create_command.run',
    )

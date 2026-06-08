"""Tests for the decision update authoring command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.decisions.command as module
from tests._command_kernel_contract_assertions import assert_main_delegates_to_run_app
from tests._command_kernel_contract_assertions import assert_run_passes_explicit_runner
from tests._command_kernel_contract_assertions import assert_run_prepares_cli_args_before_dispatch

# ============================================================================
# Test Data
# ============================================================================

CREATE_COMMAND_ATTR = '_create'
UPDATE_COMMAND_ATTR = '_update'
TRANSACTION_COMMAND_ATTR = '_transaction'
REFRESH_COMMAND_ATTR = '_refresh'
SUPERSEDE_COMMAND_ATTR = '_supersede'
ARCHIVE_COMMAND_ATTR = '_archive'
CHECK_COMMAND_ATTR = '_check'
REPORT_COMMAND_ATTR = '_report'
TRACE_COMMAND_ATTR = '_trace'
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
TRANSACTION_RUN_KWARGS = {
    'record_id': 'ADR-041',
    'from_version': '1.2',
    'version': '1.3',
    'bump': 'minor',
    'change_date': '2026-05-13',
    'review_date': '2026-05-13',
    'change_class': 'Mechanized',
    'authority_delta': 'Mechanized decision update authoring safety.',
    'impact': 'Binds update-command validation to generated artifact preflight.',
    'evidence': 'openspec/changes/archive/2026-05-13-harden-decision-update-authoring-safety/',
    'refresh_derived': False,
    'apply': False,
}
SUPERSEDE_RUN_KWARGS = {
    'record_id': 'ADR-041',
    'superseded_by': 'ADR-042',
    'from_version': '1.2',
    'version': '1.3',
    'change_date': '2026-05-14',
    'review_date': '2026-05-14',
    'authority_delta': 'Supersede package ontology authority with ADR-042.',
    'evidence': '[Decision](#decision) + [Decision Change Ledger](#decision-change-ledger)',
    'refresh_derived': False,
    'dry_run': False,
}
TRACE_RUN_KWARGS = {
    'record': 'ADR-041',
    'package': 'packages/di-effect-tooling',
    'surface': 'Tooling automation',
    'edge_type': 'implementation',
    'target_contains': 'decision',
    'limit': 25,
}

# ============================================================================
# Tests
# ============================================================================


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


def test_transaction_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=TRANSACTION_COMMAND_ATTR,
        run_kwargs=TRANSACTION_RUN_KWARGS,
        expected_fields=TRANSACTION_RUN_KWARGS,
        dispatch_attr='decision_transaction_command.run',
    )


def test_transaction_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=TRANSACTION_COMMAND_ATTR,
        run_kwargs=TRANSACTION_RUN_KWARGS,
        expected_fields=TRANSACTION_RUN_KWARGS,
        runner_attr='decision_transaction_command.run',
    )


def test_supersede_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=SUPERSEDE_COMMAND_ATTR,
        run_kwargs=SUPERSEDE_RUN_KWARGS,
        expected_fields=SUPERSEDE_RUN_KWARGS,
        dispatch_attr='decision_supersede_command.run',
    )


def test_supersede_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=SUPERSEDE_COMMAND_ATTR,
        run_kwargs=SUPERSEDE_RUN_KWARGS,
        expected_fields=SUPERSEDE_RUN_KWARGS,
        runner_attr='decision_supersede_command.run',
    )


def test_archive_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=ARCHIVE_COMMAND_ATTR,
        run_kwargs={'record_id': 'ADR-041', 'refresh_derived': False, 'dry_run': False},
        expected_fields={'record_id': 'ADR-041', 'refresh_derived': False, 'dry_run': False},
        dispatch_attr='decision_archive_command.run',
    )


def test_archive_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=ARCHIVE_COMMAND_ATTR,
        run_kwargs={'record_id': 'ADR-041', 'refresh_derived': True, 'dry_run': True},
        expected_fields={'record_id': 'ADR-041', 'refresh_derived': True, 'dry_run': True},
        runner_attr='decision_archive_command.run',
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


def test_check_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=CHECK_COMMAND_ATTR,
        run_kwargs={},
        expected_fields={},
        dispatch_attr='decision_check_command.run',
    )


def test_check_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=CHECK_COMMAND_ATTR,
        run_kwargs={},
        expected_fields={},
        runner_attr='decision_check_command.run',
    )


def test_report_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=REPORT_COMMAND_ATTR,
        run_kwargs={},
        expected_fields={},
        dispatch_attr='decision_report_command.run',
    )


def test_report_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=REPORT_COMMAND_ATTR,
        run_kwargs={},
        expected_fields={},
        runner_attr='decision_report_command.run',
    )


def test_trace_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=TRACE_COMMAND_ATTR,
        run_kwargs=TRACE_RUN_KWARGS,
        expected_fields=TRACE_RUN_KWARGS,
        dispatch_attr='decision_trace_command.run',
    )


def test_trace_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=TRACE_COMMAND_ATTR,
        run_kwargs=TRACE_RUN_KWARGS,
        expected_fields=TRACE_RUN_KWARGS,
        runner_attr='decision_trace_command.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

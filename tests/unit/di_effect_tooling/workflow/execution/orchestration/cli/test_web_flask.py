"""Tests for the package-owned web_flask orchestration CLI."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.workflow.execution.orchestration.cli.web_flask as module
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Tests
# ============================================================================


def test_command_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        run_kwargs={
            'host': '127.0.0.1',
            'port': 8080,
            'smoke_test': True,
            'timeout': 5.0,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        expected_fields={
            'host': '127.0.0.1',
            'port': 8080,
            'smoke_test': True,
            'timeout': 5.0,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        dispatch_attr='web_flask.run',
    )


def test_command_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        run_kwargs={
            'host': '127.0.0.1',
            'port': 8080,
            'smoke_test': True,
            'timeout': 5.0,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        expected_fields={
            'host': '127.0.0.1',
            'port': 8080,
            'smoke_test': True,
            'timeout': 5.0,
            'evidence_dir': None,
            'evidence_tag': None,
        },
        runner_attr='web_flask.run',
    )


def test_main_delegates_to_single_command_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, '_run_command', lambda **kwargs: 9)
    assert module.main() == 9

"""Command-kernel tests for the matrix entrypoint."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.tests.matrix.cli.run as module
from tests._command_kernel_contract_assertions import assert_main_delegates_to_run_app
from tests._command_kernel_contract_assertions import assert_run_passes_explicit_runner
from tests._command_kernel_contract_assertions import assert_run_prepares_cli_args_before_dispatch

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        run_kwargs={
            'python312': '/usr/bin/python3.12',
            'python314': '/usr/bin/python3.14',
            'envlist': 'py312',
            'fast': True,
            'evidence_dir': 'var/evidence/matrix',
            'evidence_tag': 'smoke',
        },
        expected_fields={
            'python312': '/usr/bin/python3.12',
            'python314': '/usr/bin/python3.14',
            'envlist': 'py312',
            'fast': True,
            'evidence_dir': 'var/evidence/matrix',
            'evidence_tag': 'smoke',
            'remainder': ['-k', 'matrix'],
        },
        ctx_args=['run', '--', '-k', 'matrix'],
        expected_run_tail=(['-k', 'matrix'],),
        dispatch_attr='execution_helpers._run_matrix',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        run_kwargs={
            'python312': '/usr/bin/python3.12',
            'python314': '/usr/bin/python3.14',
            'envlist': 'py312',
            'fast': True,
            'evidence_dir': 'var/evidence/matrix',
            'evidence_tag': 'smoke',
        },
        expected_fields={
            'python312': '/usr/bin/python3.12',
            'python314': '/usr/bin/python3.14',
            'envlist': 'py312',
            'fast': True,
            'evidence_dir': 'var/evidence/matrix',
            'evidence_tag': 'smoke',
            'remainder': ['-k', 'matrix'],
        },
        runner_attr='execution_helpers._run_matrix',
        ctx_args=['run', '--', '-k', 'matrix'],
        expected_runner_args=(['-k', 'matrix'],),
    )

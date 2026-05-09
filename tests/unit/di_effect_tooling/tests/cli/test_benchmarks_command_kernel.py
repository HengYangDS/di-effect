"""Command-kernel tests for the benchmarks entrypoint."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.tests.cli.benchmarks as module
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        run_kwargs={
            'output': module.DEFAULT_OUTPUT,
            'pytest_args': ['-k', 'bench'],
            'benchmark_only': True,
            'print_only': True,
        },
        expected_fields={
            'output': module.DEFAULT_OUTPUT,
            'pytest_args': ['-k', 'bench'],
            'benchmark_only': True,
            'print_only': True,
            'remainder': ['-q'],
        },
        ctx_args=['run', '--', '-q'],
        dispatch_attr='benchmarks.run',
    )


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        run_kwargs={
            'output': module.DEFAULT_OUTPUT,
            'pytest_args': ['-k', 'bench'],
            'benchmark_only': True,
            'print_only': True,
        },
        expected_fields={
            'output': module.DEFAULT_OUTPUT,
            'pytest_args': ['-k', 'bench'],
            'benchmark_only': True,
            'print_only': True,
        },
        runner_attr='benchmarks.run',
        ctx_args=['run', '--', '-q'],
        expected_overrides={'remainder': ['-q']},
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

"""Command-kernel tests for the mutation entrypoint."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.tests.cli.mutation as module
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
            'paths': ['packages/di_effect_core'],
            'runner': 'python -m pytest tests/unit/di_effect_core',
            'evidence_dir': 'var/evidence/mutation',
            'evidence_tag': 'smoke',
        },
        expected_fields={
            'paths': ['packages/di_effect_core'],
            'runner': 'python -m pytest tests/unit/di_effect_core',
            'evidence_dir': 'var/evidence/mutation',
            'evidence_tag': 'smoke',
        },
        ctx_args=['run'],
        dispatch_attr='mutation_runtime.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        run_kwargs={
            'paths': ['packages/di_effect_core'],
            'runner': 'python -m pytest tests/unit/di_effect_core',
            'evidence_dir': 'var/evidence/mutation',
            'evidence_tag': 'smoke',
        },
        expected_fields={
            'paths': ['packages/di_effect_core'],
            'runner': 'python -m pytest tests/unit/di_effect_core',
            'evidence_dir': 'var/evidence/mutation',
            'evidence_tag': 'smoke',
        },
        runner_attr='mutation_runtime.run',
        ctx_args=['run'],
    )

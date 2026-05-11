"""Command-kernel tests for the changed-tests entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.tests.changed.cli.run as module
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
            'base': 'origin/dev',
            'head': 'HEAD',
            'fallback': 'tests',
            'print_only': True,
            'evidence_dir': 'var/evidence/tests/changed',
            'evidence_tag': 'impact',
        },
        expected_fields={
            'base': 'origin/dev',
            'head': 'HEAD',
            'fallback': 'tests',
            'print_only': True,
            'evidence_dir': 'var/evidence/tests/changed',
            'evidence_tag': 'impact',
            'remainder': ['-k', 'changed'],
        },
        ctx_args=['run', '--', '-k', 'changed'],
        expected_run_tail=(['-k', 'changed'],),
        expected_script_path=Path(module.__file__),
        dispatch_attr='runtime_support._run_changed_tests',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        run_kwargs={
            'base': 'origin/dev',
            'head': 'HEAD',
            'fallback': 'tests',
            'print_only': True,
            'evidence_dir': 'var/evidence/tests/changed',
            'evidence_tag': 'impact',
        },
        expected_fields={
            'base': 'origin/dev',
            'head': 'HEAD',
            'fallback': 'tests',
            'print_only': True,
            'evidence_dir': 'var/evidence/tests/changed',
            'evidence_tag': 'impact',
            'remainder': ['-k', 'changed'],
        },
        runner_attr='runtime_support._run_changed_tests',
        ctx_args=['run', '--', '-k', 'changed'],
        expected_runner_args=(['-k', 'changed'],),
    )

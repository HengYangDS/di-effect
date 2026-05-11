"""Tests for the doc-depth check command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.checks.commands.quality as module
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ATTR = '_doc_depth'

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'root': 'docs',
            'max_depth': 4,
        },
        expected_fields={
            'root': 'docs',
            'max_depth': 4,
        },
        dispatch_attr='corpus_depth.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'root': 'docs',
            'max_depth': 4,
        },
        expected_fields={
            'root': 'docs',
            'max_depth': 4,
        },
        runner_attr='corpus_depth.run',
    )

"""Tests for the doc-uniqueness check command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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

COMMAND_ATTR = '_doc_uniqueness'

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
            'threshold': 0.9,
            'warn_only': True,
            'max_pairs': 10,
            'paths': [Path('docs/guide.md')],
        },
        expected_fields={
            'root': 'docs',
            'threshold': 0.9,
            'warn_only': True,
            'max_pairs': 10,
            'paths': [Path('docs/guide.md')],
        },
        dispatch_attr='corpus_uniqueness.run',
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
            'threshold': 0.9,
            'warn_only': True,
            'max_pairs': 10,
            'paths': [Path('docs/guide.md')],
        },
        expected_fields={
            'root': 'docs',
            'threshold': 0.9,
            'warn_only': True,
            'max_pairs': 10,
            'paths': [Path('docs/guide.md')],
        },
        runner_attr='corpus_uniqueness.run',
    )

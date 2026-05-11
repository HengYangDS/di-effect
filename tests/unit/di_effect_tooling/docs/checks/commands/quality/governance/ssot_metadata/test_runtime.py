"""Tests for the SSOT-metadata check command-kernel wrapper."""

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

COMMAND_ATTR = '_ssot_metadata'

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'scan_all': True,
            'warn_only': True,
        },
        expected_fields={
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'scan_all': True,
            'warn_only': True,
        },
        dispatch_attr='ssot_metadata_validation.run',
    )


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'scan_all': True,
            'warn_only': True,
        },
        expected_fields={
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
            'base': 'origin/dev',
            'head': 'HEAD',
            'scan_all': True,
            'warn_only': True,
        },
        runner_attr='ssot_metadata_validation.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

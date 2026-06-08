"""Tests for the superseded-adr-refs check command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.checks.commands.quality as module
from tests._command_kernel_contract_assertions import assert_main_delegates_to_run_app
from tests._command_kernel_contract_assertions import assert_run_passes_explicit_runner
from tests._command_kernel_contract_assertions import assert_run_prepares_cli_args_before_dispatch

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ATTR = '_superseded_adr_refs'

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
            'index': 'docs/decisions/adr/adr-index.md',
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
        },
        expected_fields={
            'root': 'docs',
            'index': 'docs/decisions/adr/adr-index.md',
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
        },
        dispatch_attr='superseded_adr_refs_validation.run',
    )


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'root': 'docs',
            'index': 'docs/decisions/adr/adr-index.md',
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
        },
        expected_fields={
            'root': 'docs',
            'index': 'docs/decisions/adr/adr-index.md',
            'paths': [Path('docs/guides/reference/spec-workflow.md')],
        },
        runner_attr='superseded_adr_refs_validation.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

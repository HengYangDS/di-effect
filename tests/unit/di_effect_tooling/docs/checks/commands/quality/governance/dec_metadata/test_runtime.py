"""Tests for the DEC-metadata check command-kernel wrapper."""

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

COMMAND_ATTR = '_dec_metadata'

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'paths': [Path('docs/decisions/dec/accepted/dec-001-open-spec-governance.md')],
        },
        expected_fields={
            'paths': [Path('docs/decisions/dec/accepted/dec-001-open-spec-governance.md')],
        },
        dispatch_attr='dec_metadata_validation.run',
    )


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'paths': [Path('docs/decisions/dec/accepted/dec-001-open-spec-governance.md')],
        },
        expected_fields={
            'paths': [Path('docs/decisions/dec/accepted/dec-001-open-spec-governance.md')],
        },
        runner_attr='dec_metadata_validation.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

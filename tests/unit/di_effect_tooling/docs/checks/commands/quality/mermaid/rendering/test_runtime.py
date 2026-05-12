"""Tests for the Mermaid-render check command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.docs.checks.commands.quality as module
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ATTR = '_mermaid_render'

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
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'output_dir': 'var/artifacts/docs/mermaid',
            'jobs': 0,
            'cache': True,
            'forbid_inline_neutral_theme': True,
            'strip_default_renderer': True,
            'paths': [Path('docs/guide.md')],
        },
        expected_fields={
            'root': 'docs',
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'output_dir': 'var/artifacts/docs/mermaid',
            'jobs': 0,
            'cache': True,
            'forbid_inline_neutral_theme': True,
            'strip_default_renderer': True,
            'paths': [Path('docs/guide.md')],
        },
        dispatch_attr='mermaid_rendering.run',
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
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'output_dir': 'var/artifacts/docs/mermaid',
            'jobs': 0,
            'cache': True,
            'forbid_inline_neutral_theme': True,
            'strip_default_renderer': True,
            'paths': [Path('docs/guide.md')],
        },
        expected_fields={
            'root': 'docs',
            'mermaid_config': '.config/lint/markdown/mermaid.json',
            'output_dir': 'var/artifacts/docs/mermaid',
            'jobs': 0,
            'cache': True,
            'forbid_inline_neutral_theme': True,
            'strip_default_renderer': True,
            'paths': [Path('docs/guide.md')],
        },
        runner_attr='mermaid_rendering.run',
    )


def test_mermaid_render_help_renders_without_typer_context_errors() -> None:
    result = invoke_with_stable_terminal(CliRunner(), module.app, ['mermaid-render', '--help'])

    assert result.exit_code == 0
    assert result.exception is None
    output = unwrapped_plain_output(result.output)
    assert 'Usage:' in output
    assert '--mermaid-config' in output

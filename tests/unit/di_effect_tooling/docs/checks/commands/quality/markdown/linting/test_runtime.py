"""Tests for the Markdown-lint check command-kernel wrapper."""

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

COMMAND_ATTR = '_markdown_lint'

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'config': '.config/lint/markdown/.markdownlint-cli2.yaml',
            'cache': True,
            'cache_path': 'var/cache/markdownlint.json',
            'paths': [Path('docs/guide.md')],
        },
        expected_fields={
            'config': '.config/lint/markdown/.markdownlint-cli2.yaml',
            'cache': True,
            'cache_path': 'var/cache/markdownlint.json',
            'paths': [Path('docs/guide.md')],
        },
        dispatch_attr='markdown_lint_check.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'config': '.config/lint/markdown/.markdownlint-cli2.yaml',
            'cache': True,
            'cache_path': 'var/cache/markdownlint.json',
            'paths': [Path('docs/guide.md')],
        },
        expected_fields={
            'config': '.config/lint/markdown/.markdownlint-cli2.yaml',
            'cache': True,
            'cache_path': 'var/cache/markdownlint.json',
            'paths': [Path('docs/guide.md')],
        },
        runner_attr='markdown_lint_check.run',
    )

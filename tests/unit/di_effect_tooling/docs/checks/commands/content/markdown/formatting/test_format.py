"""Tests for the doc-format check command-kernel wrapper."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.checks.commands.content as module
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.command_kernel import assert_run_passes_explicit_runner
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ATTR = '_doc_format'

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'param_uses_default', lambda *_args: True)
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'baseline': 'docs/.format_baseline.txt',
            'update_baseline': False,
            'no_baseline': False,
            'warn_only': True,
            'jobs': 4,
            'paths': [Path('docs/guide.md')],
        },
        expected_fields={
            'baseline': 'docs/.format_baseline.txt',
            'baseline_is_default': True,
            'update_baseline': False,
            'no_baseline': False,
            'warn_only': True,
            'jobs': 4,
            'paths': [Path('docs/guide.md')],
        },
        dispatch_attr='doc_format_validation.run',
    )


def test_run_marks_config_baseline_as_non_default(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}
    monkeypatch.setattr(
        module,
        'prepare_cli_args',
        lambda *_args, **_kwargs: type(
            'Args',
            (),
            {
                'baseline': None,
                'baseline_is_default': True,
                'update_baseline': False,
                'no_baseline': False,
                'warn_only': False,
                'jobs': 0,
                'paths': [],
                'applied_sources': {'baseline': 'file'},
            },
        )(),
        raising=False,
    )
    monkeypatch.setattr(
        module.doc_format_validation, 'run', lambda args: captured.update({'args': args}) or 0
    )

    exit_code = module._doc_format(
        ctx=None,
        baseline=None,
        update_baseline=False,
        no_baseline=False,
        warn_only=False,
        jobs=0,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 0
    assert captured['args'].baseline_is_default is False


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'param_uses_default', lambda *_args: True)
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        command_attr=COMMAND_ATTR,
        run_kwargs={
            'baseline': 'docs/.format_baseline.txt',
            'update_baseline': False,
            'no_baseline': False,
            'warn_only': True,
            'jobs': 4,
            'paths': [Path('docs/guide.md')],
        },
        expected_fields={
            'baseline': 'docs/.format_baseline.txt',
            'baseline_is_default': True,
            'update_baseline': False,
            'no_baseline': False,
            'warn_only': True,
            'jobs': 4,
            'paths': [Path('docs/guide.md')],
        },
        runner_attr='doc_format_validation.run',
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)

"""Tests for the package-owned scoped pre-commit CLI."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from typer.testing import CliRunner

import di_effect_tooling.repo.pre_commit.cli.scoped as module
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
            'pre_commit_config': '.pre-commit-config.yaml',
            'hook_stage': 'manual',
            'hook': None,
            'files': ['README.md'],
            'verbose': True,
            'color': True,
            'fail_fast': False,
            'show_diff_on_failure': True,
        },
        expected_fields={
            'config': '.pre-commit-config.yaml',
            'hook_stage': 'manual',
            'hook': None,
            'files': ['README.md'],
            'verbose': True,
            'color': True,
            'fail_fast': False,
            'show_diff_on_failure': True,
        },
        dispatch_attr='scoped_pre_commit.run',
    )


def test_cli_collects_retired_trailing_files(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_run(args: object) -> int:  # noqa: ANN001
        captured['config'] = args.config
        captured['files'] = list(args.files)
        return 0

    monkeypatch.setattr(module.scoped_pre_commit, 'run', _fake_run)

    result = CliRunner().invoke(
        module.app,
        [
            '--pre-commit-config',
            'custom.yaml',
            '--files',
            'pkg/demo.py',
            'pkg/extra.py',
        ],
    )

    assert result.exit_code == 0
    assert captured['config'] == 'custom.yaml'
    assert captured['files'] == ['pkg/demo.py', 'pkg/extra.py']


def test_run_passes_explicit_runtime_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_passes_explicit_runner(
        monkeypatch,
        module,
        run_kwargs={
            'pre_commit_config': '.pre-commit-config.yaml',
            'hook_stage': 'manual',
            'hook': None,
            'files': ['README.md'],
            'verbose': True,
            'color': True,
            'fail_fast': False,
            'show_diff_on_failure': True,
        },
        expected_fields={
            'pre_commit_config': '.pre-commit-config.yaml',
            'hook_stage': 'manual',
            'hook': None,
            'files': ['README.md'],
            'verbose': True,
            'color': True,
            'fail_fast': False,
            'show_diff_on_failure': True,
        },
        runner_attr='scoped_pre_commit.run',
    )


def test_main_delegates_to_single_command_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, '_run_command', lambda **kwargs: 9)
    assert module.main() == 9

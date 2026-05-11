"""Tests for the package-owned Ruff runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.python.cli.ruff as run_ruff
from tests._factories import namespace_args
from tests._factories import path_args
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_returns_one_when_ruff_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: False)

    code = run_ruff.run(path_args(mode='check', check=False))

    assert code == 1


def test_run_rejects_unsupported_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    messages = capture_emit_lines(monkeypatch, run_ruff)

    code = run_ruff.run(path_args(mode='fix', check=False))

    assert code == 2
    assert messages == ['Unsupported Ruff mode. Expected one of: check, format.']


def test_run_executes_ruff_check(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_ruff, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(
        run_ruff,
        'run_labeled_command',
        lambda label, command, cwd: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                }
            )
            or 17
        ),
    )

    code = run_ruff.run(path_args('packages/demo.py', mode='check', check=False))

    assert code == 17
    assert captured == {
        'label': 'Running ruff check',
        'command': [
            '/usr/bin/python3',
            '-m',
            'ruff',
            'check',
            'packages/demo.py',
        ],
        'cwd': tmp_path,
    }


def test_run_executes_ruff_format_with_check(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_ruff, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(
        run_ruff,
        'run_labeled_command',
        lambda label, command, cwd: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                }
            )
            or 19
        ),
    )

    code = run_ruff.run(path_args('packages/demo.py', mode='format', check=True))

    assert code == 19
    assert captured == {
        'label': 'Running ruff format',
        'command': [
            '/usr/bin/python3',
            '-m',
            'ruff',
            'format',
            '--check',
            'packages/demo.py',
        ],
        'cwd': tmp_path,
    }


def test_run_command_expands_scoped_targets(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    merged_paths = [
        Path('packages/demo.py'),
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'),
    ]

    monkeypatch.setattr(
        run_ruff,
        'run_local_prepared_command',
        lambda command_locals, **kwargs: (
            calls.update(
                {
                    'command_locals': dict(command_locals),
                    'kwargs': dict(kwargs),
                }
            )
            or 17
        ),
    )
    monkeypatch.setattr(
        run_ruff,
        'merge_scoped_target_paths',
        lambda _paths, *, targets_file: merged_paths,
    )

    code = run_ruff.run_command(
        ctx=namespace_args(args=[]),
        mode='check',
        paths=[Path('packages/direct.py')],
        check=False,
        targets_file=Path('var/cache/policy/scoped_targets/ruff.txt'),
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
    )

    assert code == 17
    assert calls['command_locals']['mode'] == 'check'
    assert calls['command_locals']['targets_file'] == Path(
        'var/cache/policy/scoped_targets/ruff.txt'
    )
    prepared = calls['kwargs']['post_prepare'](
        namespace_args(
            mode='check',
            paths=[Path('packages/direct.py')],
            check=False,
            targets_file=Path('var/cache/policy/scoped_targets/ruff.txt'),
        )
    )
    assert prepared.paths == merged_paths
    assert calls['kwargs']['runner'] is run_ruff.run


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, run_ruff)

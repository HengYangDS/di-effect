"""Tests for the Bandit package CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.lint.cli.bandit as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_command_dispatches_local_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        lambda command_locals, **kwargs: (
            captured.update(
                {
                    'command_locals': dict(command_locals),
                    'kwargs': dict(kwargs),
                }
            )
            or 5
        ),
    )

    exit_code = module.run_command(
        ctx=TestNamespace(args=[]),
        targets=[Path('packages/demo')],
        config=Path('.config/lint/python/bandit.toml'),
        output=Path('var/reports/security/bandit.json'),
        format_name='json',
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
    )

    assert exit_code == 5
    assert captured['command_locals']['targets'] == [Path('packages/demo')]
    assert captured['kwargs']['runner'] is module.run
    assert 'script_path' not in captured['kwargs']


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_build_bandit_command_includes_repo_defaults(tmp_path: Path) -> None:
    command = module.build_bandit_command(
        'bandit',
        config_file=tmp_path / 'bandit.toml',
        targets=[tmp_path / 'packages'],
        format_name='json',
        output_path=tmp_path / 'bandit.json',
    )

    assert command == [
        'bandit',
        '-c',
        str(tmp_path / 'bandit.toml'),
        '-r',
        str(tmp_path / 'packages'),
        '-f',
        'json',
        '-o',
        str(tmp_path / 'bandit.json'),
    ]


def test_run_executes_canonical_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    emitted = capture_emit_lines(monkeypatch, module)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_config_path',
        lambda path, *, root: captured.setdefault('config_input', path),  # noqa: ARG005
    )
    monkeypatch.setattr(module, 'require_executable', lambda *args, **kwargs: 'bandit')
    monkeypatch.setattr(
        module,
        'ensure_output_file',
        lambda path: captured.setdefault('output_input', path),
    )
    monkeypatch.setattr(module, 'apply_pythonpath', lambda: {'PYTHONPATH': 'configured'})
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, *, cwd, env: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                    'env': env,
                }
            )
            or 7
        ),
    )

    exit_code = module.run(
        TestNamespace(
            targets=[Path('packages')],
            config=Path('.config/lint/python/bandit.toml'),
            output=Path('var/reports/security/bandit.json'),
            format='json',
        )
    )

    assert exit_code == 7
    assert captured['config_input'] == tmp_path / '.config/lint/python/bandit.toml'
    assert captured['output_input'] == tmp_path / 'var/reports/security/bandit.json'
    assert captured == {
        'config_input': tmp_path / '.config/lint/python/bandit.toml',
        'label': 'Running Bandit',
        'command': [
            'bandit',
            '-c',
            str(tmp_path / '.config/lint/python/bandit.toml'),
            '-r',
            str(tmp_path / 'packages'),
            '-f',
            'json',
            '-o',
            str(tmp_path / 'var/reports/security/bandit.json'),
        ],
        'cwd': tmp_path,
        'env': {'PYTHONPATH': 'configured'},
        'output_input': tmp_path / 'var/reports/security/bandit.json',
    }
    assert emitted == ['Output: var/reports/security/bandit.json']


def test_run_returns_error_when_config_resolution_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_config_path', lambda path, *, root: None)  # noqa: ARG005

    exit_code = module.run(
        TestNamespace(
            targets=None,
            config=tmp_path / '.config/lint/python/bandit.toml',
            output=tmp_path / 'var/reports/security/bandit.json',
            format='json',
        )
    )

    assert exit_code == 1

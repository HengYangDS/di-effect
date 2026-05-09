"""Tests for the Import Linter package CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.lint.cli.import_linter as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app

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
        config=Path('.config/lint/python/import-linter.ini'),
        contract=['layers'],
        cache_dir=Path('var/cache/import-linter'),
        cache=True,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
    )

    assert exit_code == 5
    assert captured['command_locals']['contract'] == ['layers']
    assert captured['kwargs']['runner'] is module.run
    assert 'script_path' not in captured['kwargs']


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_build_import_linter_command_includes_cache_and_contracts(tmp_path: Path) -> None:
    command = module.build_import_linter_command(
        'lint-imports',
        config_file=tmp_path / 'import-linter.ini',
        cache=True,
        cache_dir=tmp_path / 'var' / 'cache' / 'import-linter',
        contracts=['layers', 'public'],
    )

    assert command == [
        'lint-imports',
        '--config',
        str(tmp_path / 'import-linter.ini'),
        '--cache-dir',
        str((tmp_path / 'var' / 'cache' / 'import-linter').resolve()),
        '--contract',
        'layers',
        '--contract',
        'public',
    ]


def test_run_executes_canonical_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_config_path',
        lambda path, *, root: captured.setdefault('config_input', path),
    )  # noqa: ARG005
    monkeypatch.setattr(module, 'require_executable', lambda *args, **kwargs: 'lint-imports')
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
            config=Path('.config/lint/python/import-linter.ini'),
            contract=['layers'],
            cache_dir=Path('var/cache/import-linter'),
            cache=True,
        )
    )

    assert exit_code == 7
    assert captured['config_input'] == tmp_path / '.config/lint/python/import-linter.ini'
    assert captured == {
        'config_input': tmp_path / '.config/lint/python/import-linter.ini',
        'label': 'Running Import Linter',
        'command': [
            'lint-imports',
            '--config',
            str(tmp_path / '.config/lint/python/import-linter.ini'),
            '--cache-dir',
            str((tmp_path / 'var/cache/import-linter').resolve()),
            '--contract',
            'layers',
        ],
        'cwd': tmp_path,
        'env': {'PYTHONPATH': 'configured'},
    }

"""Tests for di_effect_tooling.mcp.__main__."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

import di_effect_tooling.mcp.__main__ as main_module
from di_effect_stdlib.config.loaders.files import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_looks_like_checkout_root_accepts_repo_shape(tmp_path: Path):
    (tmp_path / '.git').mkdir()
    (tmp_path / 'packages').mkdir()
    (tmp_path / '.config' / 'tooling').mkdir(parents=True)
    write_toml_mapping(tmp_path / 'pyproject.toml', {'project': {'name': 'di-effect'}})

    assert main_module._looks_like_checkout_root(tmp_path) is True  # noqa: SLF001


def test_route_current_checkout_returns_none_when_module_matches_repo(tmp_path: Path):
    assert main_module._route_current_checkout(tmp_path, tmp_path) is None  # noqa: SLF001


def test_route_current_checkout_reexecutes_other_checkout(monkeypatch, tmp_path: Path):
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    module_root = tmp_path / 'primary'
    module_root.mkdir()
    monkeypatch.delenv(main_module._ACTIVE_ROOT_ENV, raising=False)  # noqa: SLF001
    monkeypatch.setattr(main_module, '_run_current_checkout_module', lambda root: 17)

    assert main_module._route_current_checkout(repo_root, module_root) == 17  # noqa: SLF001


def test_route_current_checkout_raises_when_reexec_does_not_switch(monkeypatch, tmp_path: Path):
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    module_root = tmp_path / 'primary'
    module_root.mkdir()
    monkeypatch.setenv(main_module._ACTIVE_ROOT_ENV, str(repo_root))  # noqa: SLF001

    with pytest.raises(SystemExit, match='Unable to activate current checkout'):
        main_module._route_current_checkout(repo_root, module_root)  # noqa: SLF001


def test_run_current_checkout_module_uses_repo_pythonpath(monkeypatch, tmp_path: Path):
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    captured = {}
    monkeypatch.setattr(main_module, 'build_pythonpath', lambda root: 'BASE')
    monkeypatch.setattr(main_module.sys, 'argv', ['di_effect_tooling.mcp', 'smoke', '--json'])

    def _capture_call(command, env, cwd):  # noqa: ANN001
        captured['command'] = list(command)
        captured['env'] = dict(env)
        captured['cwd'] = cwd
        return 0

    monkeypatch.setattr(main_module.subprocess, 'call', _capture_call)

    assert main_module._run_current_checkout_module(repo_root) == 0  # noqa: SLF001
    assert captured['command'] == [sys.executable, '-m', 'di_effect_tooling.mcp', 'smoke', '--json']
    assert captured['env']['PYTHONPATH'] == 'BASE'
    assert captured['env'][main_module._ACTIVE_ROOT_ENV] == str(repo_root)  # noqa: SLF001
    assert captured['cwd'] == str(Path.cwd())


def test_current_module_repo_root_resolves_from_module_file(monkeypatch, request):
    temp_dir = TemporaryDirectory(prefix='di-mcp-')
    request.addfinalizer(temp_dir.cleanup)
    checkout_root = Path(temp_dir.name) / 'task'
    checkout_root.mkdir()
    module_file = checkout_root / 'p' / '__main__.py'
    module_file.parent.mkdir(parents=True)
    module_file.write_text('# test\n', encoding='utf-8')
    (checkout_root / '.git').mkdir()
    (checkout_root / 'packages').mkdir(exist_ok=True)
    (checkout_root / '.config' / 'tooling').mkdir(parents=True)
    write_toml_mapping(checkout_root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    monkeypatch.setattr(main_module, '__file__', str(module_file))

    assert main_module._current_module_repo_root() == checkout_root.resolve()  # noqa: SLF001


def test_main_runs_cli_without_reexec(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(main_module, '_resolve_entrypoint_repo_root', lambda: tmp_path)
    monkeypatch.setattr(main_module, '_current_module_repo_root', lambda: tmp_path)
    monkeypatch.setattr(main_module, 'apply_repo_pythonpath', lambda *_args, **_kwargs: tmp_path)
    captured = {}

    def _cli_main():
        captured['cli'] = True
        return 23

    monkeypatch.setattr(main_module, '_load_cli_main', lambda: _cli_main)

    assert main_module.main() == 23
    assert captured['cli'] is True

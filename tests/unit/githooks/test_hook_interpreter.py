"""Tests for Git hook interpreter bootstrap."""

# ============================================================================
# Imports
# ============================================================================

import ast
import importlib
import os
import sys
from pathlib import Path

import pytest

# ============================================================================
# Test Data
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]
GITHOOKS_ROOT = REPO_ROOT / '.githooks'
HOOK_ENTRYPOINTS = (
    'commit-msg',
    'post-checkout',
    'post-merge',
    'post-rewrite',
    'pre-commit',
    'pre-push',
    'prepare-commit-msg',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _load_interpreter_module() -> object:
    """Import the hook interpreter module through the same root Git adds to hooks."""
    sys.path.insert(0, str(GITHOOKS_ROOT))
    try:
        return importlib.import_module('_hook.repo.interpreter')
    finally:
        sys.path.remove(str(GITHOOKS_ROOT))


def _write_executable(path: Path) -> Path:
    """Create one executable placeholder file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('#!/bin/sh\n', encoding='utf-8')
    path.chmod(path.stat().st_mode | 0o111)
    return path


# ============================================================================
# Tests
# ============================================================================


def test_interpreter_bootstrap_parses_under_python36_grammar() -> None:
    source = (GITHOOKS_ROOT / '_hook' / 'repo' / 'interpreter.py').read_text(encoding='utf-8')

    ast.parse(source, filename='.githooks/_hook/repo/interpreter.py', feature_version=(3, 6))


def test_hook_entrypoints_guard_runtime_before_repo_loading_import() -> None:
    for hook_name in HOOK_ENTRYPOINTS:
        text = (GITHOOKS_ROOT / hook_name).read_text(encoding='utf-8')

        assert text.index('hook_interpreter.ensure_hook_runtime(__file__)') < text.index(
            'import _hook.repo.loading as repo_loading'
        )


def test_resolve_supported_python_prefers_active_worktree_host_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_interpreter_module()
    active_python = _write_executable(
        tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python3.12'
    )
    monkeypatch.setattr(
        module, '_candidate_is_supported', lambda path, _root, _env: path == str(active_python)
    )

    assert module._resolve_supported_python(tmp_path, {}) == str(active_python)  # noqa: SLF001


def test_resolve_supported_python_reuses_primary_worktree_host_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_interpreter_module()
    active = tmp_path / 'task'
    primary = tmp_path / 'primary'
    active.mkdir()
    primary_python = _write_executable(
        primary / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python3.12'
    )
    monkeypatch.setattr(module, '_resolve_primary_worktree_root', lambda _root: primary)
    monkeypatch.setattr(
        module,
        '_candidate_is_supported',
        lambda path, _root, _env: path == str(primary_python),
    )

    assert module._resolve_supported_python(active, {}) == str(primary_python)  # noqa: SLF001


def test_ensure_hook_runtime_reexecs_before_repo_imports(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_interpreter_module()
    hook = tmp_path / '.githooks' / 'pre-commit'
    hook.parent.mkdir()
    hook.write_text('#!/usr/bin/env python\n', encoding='utf-8')
    calls = {}

    monkeypatch.setattr(module, '_runtime_is_supported', lambda _version: False)
    monkeypatch.setattr(module, '_resolve_supported_python', lambda _root, _env: '/repo/python3.12')

    def _fake_execve(path: object, argv: object, env: object) -> None:
        calls['path'] = path
        calls['argv'] = list(argv)
        calls['env'] = dict(env)
        raise SystemExit(0)

    monkeypatch.setattr(os, 'execve', _fake_execve)

    with pytest.raises(SystemExit) as exc_info:
        module.ensure_hook_runtime(str(hook))

    assert exc_info.value.code == 0
    assert calls['path'] == '/repo/python3.12'
    assert calls['argv'][:2] == ['/repo/python3.12', str(hook.resolve())]
    assert calls['env'][module.REEXEC_MARKER_ENV] == '1'
    assert calls['env'][module.PYTHON_OVERRIDE_ENV] == '/repo/python3.12'


def test_ensure_hook_runtime_reexecs_supported_noncanonical_python(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module = _load_interpreter_module()
    hook = tmp_path / '.githooks' / 'post-checkout'
    hook.parent.mkdir()
    hook.write_text('#!/usr/bin/env python\n', encoding='utf-8')
    calls = {}

    monkeypatch.setattr(module.sys, 'version_info', (3, 14, 6, 'final', 0))
    monkeypatch.setattr(module.sys, 'executable', '/opt/homebrew/opt/python@3.14/bin/python3')
    monkeypatch.setattr(
        module,
        '_resolve_supported_python',
        lambda _root, _env: '/repo/.pixi/envs/di-effect/bin/python3.12',
    )

    def _fake_execve(path: object, argv: object, env: object) -> None:
        calls['path'] = path
        calls['argv'] = list(argv)
        calls['env'] = dict(env)
        raise SystemExit(0)

    monkeypatch.setattr(os, 'execve', _fake_execve)

    with pytest.raises(SystemExit) as exc_info:
        module.ensure_hook_runtime(str(hook))

    assert exc_info.value.code == 0
    assert calls['path'] == '/repo/.pixi/envs/di-effect/bin/python3.12'
    assert calls['argv'][:2] == ['/repo/.pixi/envs/di-effect/bin/python3.12', str(hook.resolve())]


def test_ensure_hook_runtime_fails_with_actionable_floor_message(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    module = _load_interpreter_module()
    hook = tmp_path / '.githooks' / 'pre-commit'
    hook.parent.mkdir()
    hook.write_text('#!/usr/bin/env python\n', encoding='utf-8')

    monkeypatch.setattr(module, '_runtime_is_supported', lambda _version: False)
    monkeypatch.setattr(module, '_resolve_supported_python', lambda _root, _env: None)

    with pytest.raises(SystemExit) as exc_info:
        module.ensure_hook_runtime(str(hook))

    assert exc_info.value.code == 126
    err = capsys.readouterr().err
    assert 'Git hook requires Python 3.12+' in err
    assert 'di-effect env python --ensure' in err

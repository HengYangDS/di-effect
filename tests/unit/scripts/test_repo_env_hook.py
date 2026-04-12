"""Tests for .githooks/_repo_env."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import SimpleNamespace

import pytest

# ============================================================================
# Helpers
# ============================================================================


def _load_repo_env_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    script_path = hooks_dir / '_repo_env.py'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('repo_env_hook', str(script_path))
        spec = importlib.util.spec_from_loader('repo_env_hook', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load repo env hook at {script_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


repo_env_hook = _load_repo_env_module()

# ============================================================================
# Tests
# ============================================================================


def test_read_hook_text_lines_prefers_canonical_text_module(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / 'sample.txt'
    path.write_text('ignored\n', encoding='utf-8')
    captured = {}

    def _fake_read_lines(target: Path, **kwargs):  # noqa: ANN001
        captured['path'] = target
        captured['kwargs'] = kwargs
        return ['alpha', 'beta']

    monkeypatch.setattr(
        repo_env_hook,
        'load_stdlib_text_module',
        lambda: SimpleNamespace(read_lines=_fake_read_lines),
    )

    lines = repo_env_hook.read_hook_text_lines(path, encoding='utf-8', errors='replace')

    assert lines == ['alpha', 'beta']
    assert captured == {
        'path': path,
        'kwargs': {'encoding': 'utf-8', 'errors': 'replace'},
    }


def test_read_hook_text_lines_uses_local_bootstrap_fallback(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / 'sample.txt'
    path.write_text('alpha\nbeta\n', encoding='utf-8')

    def _raise_import_error() -> None:
        raise ImportError('broken bootstrap')

    monkeypatch.setattr(repo_env_hook, 'load_stdlib_text_module', _raise_import_error)

    assert repo_env_hook.read_hook_text_lines(path, encoding='utf-8') == ['alpha', 'beta']


def test_read_hook_text_lines_does_not_mask_canonical_decode_errors(monkeypatch) -> None:
    def _raise_decode_error(_target: Path, **_kwargs):  # noqa: ANN001
        raise UnicodeDecodeError('utf-8', b'\xff', 0, 1, 'invalid start byte')

    monkeypatch.setattr(
        repo_env_hook,
        'load_stdlib_text_module',
        lambda: SimpleNamespace(read_lines=_raise_decode_error),
    )

    with pytest.raises(UnicodeDecodeError):
        repo_env_hook.read_hook_text_lines(Path('broken.txt'))

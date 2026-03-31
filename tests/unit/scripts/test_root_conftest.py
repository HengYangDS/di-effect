"""Tests for repository root conftest.py helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

# ============================================================================
# Helpers
# ============================================================================


def _locate_repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / 'conftest.py').is_file() and (candidate / 'packages').is_dir():
            return candidate
    raise RuntimeError('Unable to locate repository root for conftest.py')


def _load_repo_conftest():
    root = _locate_repo_root(Path(__file__).resolve())
    script_path = root / 'conftest.py'
    spec = importlib.util.spec_from_file_location('repo_root_conftest', script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Unable to load repository conftest at {script_path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _touch_dir(path: Path, *, mtime: Optional[float] = None) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if mtime is not None:
        os.utime(str(path), (mtime, mtime))


repo_conftest = _load_repo_conftest()

# ============================================================================
# Tests
# ============================================================================


def test_resolve_pytest_run_dir_resolves_relative_basetemp(monkeypatch, tmp_path: Path):
    run_dir = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-100-200'
    run_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(repo_conftest, '_REPO_ROOT', tmp_path)
    config = SimpleNamespace(option=SimpleNamespace(basetemp='var/tmp/pytest/run-100-200'))

    resolved = repo_conftest._resolve_pytest_run_dir(config)  # noqa: SLF001

    assert resolved == run_dir.resolve()


def test_cleanup_pytest_run_dirs_removes_only_stale_siblings(tmp_path: Path):
    base = tmp_path / 'var' / 'tmp' / 'pytest'
    current = base / 'run-100-200'
    stale = base / 'run-101-201'
    fresh = base / 'run-102-202'
    manual = base / 'manual-cache'
    old = time.time() - 7200

    _touch_dir(current)
    _touch_dir(stale, mtime=old)
    _touch_dir(fresh)
    _touch_dir(manual, mtime=old)

    repo_conftest._cleanup_pytest_run_dirs(current, stale_after_seconds=60)  # noqa: SLF001

    assert current.exists()
    assert not stale.exists()
    assert fresh.exists()
    assert manual.exists()


def test_pytest_sessionfinish_removes_configured_run_dir(monkeypatch, tmp_path: Path):
    current = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-200-300'
    sibling = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-201-301'
    _touch_dir(current)
    _touch_dir(sibling, mtime=time.time() - (repo_conftest._PYTEST_RUN_STALE_SECONDS + 60))  # noqa: SLF001
    monkeypatch.setattr(repo_conftest, '_cleanup_root_pycache', lambda: None)
    monkeypatch.setattr(repo_conftest, '_cleanup_root_benchmarks', lambda: None)
    session = SimpleNamespace(config=SimpleNamespace(option=SimpleNamespace(basetemp=str(current))))

    repo_conftest.pytest_sessionfinish(session, exitstatus=0)

    assert not current.exists()
    assert not sibling.exists()


def test_configure_pytest_cache_redirects_to_fallback_when_default_is_unwritable(
    monkeypatch,
    tmp_path: Path,
):
    default_cache = tmp_path / 'var' / 'cache' / 'pytest_cache'
    fallback_cache = tmp_path / 'var' / 'tmp' / 'pytest' / 'cache'
    cache = SimpleNamespace(_cachedir=default_cache)
    config = SimpleNamespace(cache=cache)
    monkeypatch.setattr(repo_conftest, '_PYTEST_CACHE_FALLBACK_DIR', fallback_cache)
    calls = []

    def _fake_ensure(path: Path) -> bool:
        calls.append(path)
        return path == fallback_cache

    monkeypatch.setattr(repo_conftest, '_ensure_directory_writable', _fake_ensure)

    repo_conftest._configure_pytest_cache(config)  # noqa: SLF001

    assert cache._cachedir == fallback_cache
    assert calls == [default_cache, fallback_cache]


def test_configure_pytest_cache_keeps_default_when_writable(monkeypatch, tmp_path: Path):
    default_cache = tmp_path / 'var' / 'cache' / 'pytest_cache'
    cache = SimpleNamespace(_cachedir=default_cache)
    config = SimpleNamespace(cache=cache)
    calls = []

    def _fake_ensure(path: Path) -> bool:
        calls.append(path)
        return path == default_cache

    monkeypatch.setattr(repo_conftest, '_ensure_directory_writable', _fake_ensure)

    repo_conftest._configure_pytest_cache(config)  # noqa: SLF001

    assert cache._cachedir == default_cache
    assert calls == [default_cache]

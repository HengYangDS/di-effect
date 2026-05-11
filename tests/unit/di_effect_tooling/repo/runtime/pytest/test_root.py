"""Tests for repository root pytest runtime."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import os
import time
import warnings
from pathlib import Path
from types import ModuleType
from typing import Optional

import pytest

from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _load_repo_conftest() -> ModuleType:
    root = resolve_repo_root(Path(__file__))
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


# ============================================================================
# Tests
# ============================================================================


def test_resolve_pytest_run_dir_resolves_relative_basetemp(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    run_dir = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-100-200'
    run_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(repo_conftest, '_REPO_ROOT', tmp_path)
    config = TestNamespace(option=TestNamespace(basetemp='var/tmp/pytest/run-100-200'))

    resolved = repo_conftest._resolve_pytest_run_dir(config)  # noqa: SLF001

    assert resolved == run_dir.resolve()


def test_cleanup_pytest_run_dirs_removes_only_stale_siblings(tmp_path: Path) -> None:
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


def test_pytest_sessionfinish_removes_configured_run_dir(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    current = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-200-300'
    sibling = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-201-301'
    _touch_dir(current)
    _touch_dir(sibling, mtime=time.time() - (repo_conftest._PYTEST_RUN_STALE_SECONDS + 60))  # noqa: SLF001
    monkeypatch.setattr(repo_conftest, '_cleanup_root_pycache', lambda: None)
    monkeypatch.setattr(repo_conftest, '_cleanup_root_benchmarks', lambda: None)
    session = TestNamespace(config=TestNamespace(option=TestNamespace(basetemp=str(current))))

    repo_conftest.pytest_sessionfinish(session, exitstatus=0)

    assert not current.exists()
    assert not sibling.exists()


def test_configure_pytest_cache_redirects_to_fallback_when_default_is_unwritable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    default_cache = tmp_path / 'var' / 'cache' / 'pytest_cache'
    fallback_cache = tmp_path / 'var' / 'tmp' / 'pytest' / 'cache'
    cache = TestNamespace(_cachedir=default_cache)
    config = TestNamespace(cache=cache)
    monkeypatch.setattr(repo_conftest, '_PYTEST_CACHE_FALLBACK_DIR', fallback_cache)
    calls = []

    def _fake_ensure(path: Path) -> bool:
        calls.append(path)
        return path == fallback_cache

    monkeypatch.setattr(repo_conftest, '_ensure_directory_writable', _fake_ensure)

    repo_conftest._configure_pytest_cache(config)  # noqa: SLF001

    assert cache._cachedir == fallback_cache
    assert calls == [default_cache, fallback_cache]


def test_configure_pytest_cache_keeps_default_when_writable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    default_cache = tmp_path / 'var' / 'cache' / 'pytest_cache'
    cache = TestNamespace(_cachedir=default_cache)
    config = TestNamespace(cache=cache)
    calls = []

    def _fake_ensure(path: Path) -> bool:
        calls.append(path)
        return path == default_cache

    monkeypatch.setattr(repo_conftest, '_ensure_directory_writable', _fake_ensure)

    repo_conftest._configure_pytest_cache(config)  # noqa: SLF001

    assert cache._cachedir == default_cache
    assert calls == [default_cache]


def test_configure_benchmark_storage_redirects_root_default_without_warning(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    benchmark_storage = tmp_path / 'var' / 'benchmarks'
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(repo_conftest, '_REPO_ROOT', tmp_path)
    monkeypatch.setattr(repo_conftest, '_BENCHMARK_STORAGE', benchmark_storage)
    monkeypatch.setattr(
        repo_conftest,
        '_BENCHMARK_ROOT_ARTIFACTS_RESOLVED',
        {
            (tmp_path / '.benchmarks').resolve(),
            (tmp_path / 'benchmarks').resolve(),
        },
    )
    config = TestNamespace(option=TestNamespace(benchmark_storage='file://./.benchmarks'))

    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always')
        repo_conftest._configure_benchmark_storage(config)  # noqa: SLF001

    assert captured == []
    assert config.option.benchmark_storage == 'file://./var/benchmarks'
    assert benchmark_storage.is_dir()


# ============================================================================
# Module State
# ============================================================================

repo_conftest = _load_repo_conftest()

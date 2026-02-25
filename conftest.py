"""Pytest configuration for repository defaults.

Responsibility: configure basetemp and benchmark storage under var/.
Usage: discovered by pytest for repository test sessions.
Boundary: does not define test cases or suite-specific fixtures.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import tempfile
import time
import warnings
from pathlib import Path
from typing import Optional

import pytest

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'pytest_configure',
    'pytest_sessionfinish',
]

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parent
_DEFAULT_BASETEMP = Path(tempfile.gettempdir()) / 'di-effect-pytest'
_BENCHMARK_STORAGE = _REPO_ROOT / 'var' / 'benchmarks'
_BENCHMARK_DEFAULTS = {'.benchmarks', 'benchmarks'}
_BENCHMARK_FILE_SCHEME = 'file://'
_BENCHMARK_ROOT_ARTIFACTS = (_REPO_ROOT / '.benchmarks', _REPO_ROOT / 'benchmarks')
_BENCHMARK_ROOT_ARTIFACTS_RESOLVED = {path.resolve() for path in _BENCHMARK_ROOT_ARTIFACTS}

# ============================================================================
# Public API
# ============================================================================


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    """Prepare pytest runtime defaults and cleanup hooks."""
    _configure_basetemp(config)
    _configure_benchmark_storage(config)
    _cleanup_root_pycache()
    _cleanup_root_benchmarks()


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Finalize pytest session and remove stray caches."""
    _ = (session, exitstatus)
    _cleanup_root_pycache()
    _cleanup_root_benchmarks()


# ============================================================================
# Private Helpers
# ============================================================================


# Basetemp


def _configure_basetemp(config: pytest.Config) -> None:
    """Configure basetemp."""
    basetemp = getattr(config.option, 'basetemp', None)
    if basetemp:
        base = Path(basetemp)
        if not base.is_absolute():
            base = (_REPO_ROOT / base).resolve()
    else:
        base = _DEFAULT_BASETEMP

    base.mkdir(parents=True, exist_ok=True)
    stamp = f'run-{os.getpid()}-{int(time.time() * 1000)}'
    config.option.basetemp = str(base / stamp)


# Benchmark Storage


def _benchmark_storage_path(storage: str) -> Optional[Path]:
    """Resolve a benchmark storage string to a local path."""
    if '://' in storage and not storage.startswith(_BENCHMARK_FILE_SCHEME):
        return None
    if storage.startswith(_BENCHMARK_FILE_SCHEME):
        storage = storage[len(_BENCHMARK_FILE_SCHEME) :]
    if not storage:
        return None
    path = Path(storage)
    if not path.is_absolute():
        path = (_REPO_ROOT / path).resolve()
    return path


def _configure_benchmark_storage(config: pytest.Config) -> None:
    """Keep benchmark output under var/ to avoid root artifacts."""
    option = getattr(config, 'option', None)
    if option is None:
        return

    storage = getattr(option, 'benchmark_storage', None)
    if not storage or storage in _BENCHMARK_DEFAULTS:
        option.benchmark_storage = str(_BENCHMARK_STORAGE)
        _BENCHMARK_STORAGE.mkdir(parents=True, exist_ok=True)
        return

    target = _benchmark_storage_path(storage)
    if target is None:
        return
    if target.resolve() in _BENCHMARK_ROOT_ARTIFACTS_RESOLVED:
        option.benchmark_storage = str(_BENCHMARK_STORAGE)
        _BENCHMARK_STORAGE.mkdir(parents=True, exist_ok=True)
        warnings.warn(
            'Benchmark storage points at repo root; redirecting to var/benchmarks.',
            pytest.PytestWarning,
            stacklevel=2,
        )
        return
    target.mkdir(parents=True, exist_ok=True)


# Cache Cleanup


def _cleanup_root_pycache() -> None:
    """Clean up root pycache."""
    candidate = _REPO_ROOT / '__pycache__'
    if not candidate.exists():
        return

    if candidate.is_dir():
        shutil.rmtree(candidate, ignore_errors=True)
        return

    try:
        candidate.unlink()
    except OSError:
        return


def _cleanup_root_benchmarks() -> None:
    """Remove stray benchmark artifacts from the repo root."""
    for candidate in _BENCHMARK_ROOT_ARTIFACTS:
        if not candidate.exists():
            continue
        if candidate.is_dir():
            shutil.rmtree(candidate, ignore_errors=True)
            continue
        try:
            candidate.unlink()
        except OSError:
            continue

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

from repo_startup import bootstrap_repo_paths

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
_PYTEST_RUN_PREFIX = 'run-'
_PYTEST_RUN_STALE_SECONDS = 12 * 60 * 60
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
    _cleanup_pytest_run_dirs(_resolve_pytest_run_dir(config))
    _configure_benchmark_storage(config)
    _cleanup_root_pycache()
    _cleanup_root_benchmarks()


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Finalize pytest session and remove stray caches."""
    _ = (session, exitstatus)
    _cleanup_pytest_run_dirs(_resolve_pytest_run_dir(session.config), remove_current=True)
    _cleanup_root_pycache()
    _cleanup_root_benchmarks()


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_import_paths() -> bool:
    """Ensure pytest collects tests against the current checkout paths."""
    bootstrap_repo_paths(_REPO_ROOT)
    return True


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


def _resolve_pytest_run_dir(config: pytest.Config) -> Optional[Path]:
    """Resolve the configured pytest run directory."""
    option = getattr(config, 'option', None)
    if option is None:
        return None

    basetemp = getattr(option, 'basetemp', None)
    if not basetemp:
        return None

    run_dir = Path(basetemp)
    if not run_dir.is_absolute():
        run_dir = (_REPO_ROOT / run_dir).resolve()
    return run_dir


def _cleanup_pytest_run_dirs(
    active_run: Optional[Path],
    *,
    remove_current: bool = False,
    stale_after_seconds: int = _PYTEST_RUN_STALE_SECONDS,
) -> None:
    """Remove stale pytest run directories and optionally the active run."""
    if active_run is None:
        return

    parent = active_run.parent
    if not parent.exists() or not parent.is_dir():
        return

    cutoff = time.time() - stale_after_seconds
    try:
        candidates = list(parent.iterdir())
    except OSError:
        return

    for candidate in candidates:
        if not _is_pytest_run_candidate(candidate):
            continue
        if _handle_active_pytest_run(
            candidate,
            active_run,
            remove_current=remove_current,
        ):
            continue
        if not _is_stale_pytest_run_dir(candidate, cutoff=cutoff):
            continue

        shutil.rmtree(candidate, ignore_errors=True)


def _is_pytest_run_candidate(candidate: Path) -> bool:
    """Return whether one path is a managed pytest run directory."""
    return candidate.is_dir() and candidate.name.startswith(_PYTEST_RUN_PREFIX)


def _handle_active_pytest_run(
    candidate: Path,
    active_run: Path,
    *,
    remove_current: bool,
) -> bool:
    """Return whether one candidate is the active run and handle optional cleanup."""
    if candidate != active_run:
        return False
    if remove_current:
        shutil.rmtree(candidate, ignore_errors=True)
    return True


def _is_stale_pytest_run_dir(candidate: Path, *, cutoff: float) -> bool:
    """Return whether one pytest run directory is stale enough to remove."""
    try:
        return candidate.stat().st_mtime <= cutoff
    except OSError:
        return True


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


# ============================================================================
# Module State
# ============================================================================

_BOOTSTRAPPED = _bootstrap_import_paths()

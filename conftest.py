"""Repository-level pytest configuration."""

import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse
from urllib.request import url2pathname

import pytest

_REPO_ROOT = Path(__file__).resolve().parent
_DEFAULT_BENCHMARK_STORAGE = 'var/benchmarks'
_BENCHMARK_STORAGE = str((_REPO_ROOT / _DEFAULT_BENCHMARK_STORAGE).resolve())


def _format_benchmark_storage(value: str) -> str:
    """Internal helper for format benchmark storage."""
    if not value:
        return _BENCHMARK_STORAGE
    if value.startswith('file://'):
        parsed = urlparse(value)
        if parsed.scheme == 'file':
            path = url2pathname(parsed.path)
            if parsed.netloc and parsed.netloc not in ('', 'localhost'):
                path = f'//{parsed.netloc}{path}'
            if path:
                return str(Path(path).resolve())
            return _BENCHMARK_STORAGE
    if '://' in value:
        return value
    path = Path(value)
    if not path.is_absolute():
        path = _REPO_ROOT / value
    return str(path.resolve())


def _ensure_benchmark_storage_env(storage: str) -> None:
    """Ensure benchmark storage env."""
    current = os.environ.get('PYTEST_BENCHMARK_STORAGE')
    if current and not _needs_storage_override(current):
        return
    os.environ['PYTEST_BENCHMARK_STORAGE'] = storage


def pytest_addoption(parser) -> None:
    parser.addini(
        'benchmark_storage',
        'Benchmark storage path or URI used by pytest-benchmark.',
        default=_DEFAULT_BENCHMARK_STORAGE,
    )


def _needs_storage_override(value: str) -> bool:
    """Return whether storage override."""
    normalized = value.replace('\\', '/')
    return '/.benchmarks' in normalized or normalized.endswith('.benchmarks')


def _coerce_path(value) -> Path:
    """Internal helper for coerce path."""
    try:
        return Path(value)
    except TypeError:
        return Path(str(value))


def _resolve_root_path(config) -> Path:
    """Resolve root path."""
    root = getattr(config, 'rootpath', None) or getattr(config, 'rootdir', None) or _REPO_ROOT
    return _coerce_path(root).resolve()


def _resolve_benchmark_candidate(config, current_path) -> Optional[Path]:
    """Resolve benchmark candidate."""
    root_path = _resolve_root_path(config)
    candidate = _coerce_path(current_path)
    if not candidate.is_absolute():
        candidate = (root_path / candidate).resolve()
    else:
        candidate = candidate.resolve()
    if candidate.name != '.benchmarks':
        return None
    if candidate.parent != root_path:
        return None
    return candidate


def _load_benchmark_storage():
    """Load benchmark storage."""
    try:
        from pytest_benchmark.utils import load_storage
    except ImportError:
        return None
    return load_storage


def _normalize_benchmark_session_storage(config, storage: str) -> None:
    """Normalize benchmark session storage."""
    session = getattr(config, '_benchmarksession', None)
    if session is None:
        return
    current = getattr(session, 'storage', None)
    if current is None:
        return
    current_path = getattr(current, 'path', None)
    if current_path is None:
        return
    candidate = _resolve_benchmark_candidate(config, current_path)
    if candidate is None:
        return
    load_storage = _load_benchmark_storage()
    if load_storage is None:
        return
    session.storage = load_storage(
        storage,
        logger=session.logger,
        default_machine_id=session.machine_id,
        netrc=config.getoption('benchmark_netrc'),
    )
    if candidate.exists():
        shutil.rmtree(candidate, ignore_errors=True)


def _cleanup_root_benchmarks() -> None:
    """Internal helper for cleanup root benchmarks."""
    candidate = _REPO_ROOT / '.benchmarks'
    if not candidate.exists():
        return
    if candidate.is_dir():
        shutil.rmtree(candidate, ignore_errors=True)
    else:
        try:
            candidate.unlink()
        except OSError:
            return


def _cleanup_root_pycache() -> None:
    """Internal helper for cleanup root pycache."""
    candidate = _REPO_ROOT / '__pycache__'
    if not candidate.exists():
        return
    if candidate.is_dir():
        shutil.rmtree(candidate, ignore_errors=True)
    else:
        try:
            candidate.unlink()
        except OSError:
            return


def _configure_basetemp(config) -> None:
    """Internal helper for configure basetemp."""
    basetemp = getattr(config.option, 'basetemp', None)
    if basetemp:
        base = Path(basetemp)
        if not base.is_absolute():
            base = (_REPO_ROOT / base).resolve()
    else:
        base = Path(tempfile.gettempdir()) / 'di-effect-pytest'
    if os.name == 'nt':
        base = Path(tempfile.gettempdir()) / 'di-effect-pytest'
    base.mkdir(parents=True, exist_ok=True)
    stamp = f'run-{os.getpid()}-{int(time.time() * 1000)}'
    config.option.basetemp = str(base / stamp)


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config) -> None:
    _configure_basetemp(config)
    if not hasattr(config.option, 'benchmark_storage'):
        return
    storage = config.option.benchmark_storage
    if not storage or _needs_storage_override(storage):
        storage = _format_benchmark_storage(config.getini('benchmark_storage'))
        config.option.benchmark_storage = storage
    _ensure_benchmark_storage_env(storage)
    _cleanup_root_benchmarks()
    _cleanup_root_pycache()


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session) -> None:
    config = session.config
    if not hasattr(config.option, 'benchmark_storage'):
        return
    storage = config.option.benchmark_storage
    if not storage or _needs_storage_override(storage):
        storage = _format_benchmark_storage(config.getini('benchmark_storage'))
        config.option.benchmark_storage = storage
    _normalize_benchmark_session_storage(config, storage)
    _cleanup_root_benchmarks()


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus) -> None:
    _ = (session, exitstatus)
    _cleanup_root_benchmarks()
    _cleanup_root_pycache()

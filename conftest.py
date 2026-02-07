"""Repository-level pytest configuration."""

import os
import shutil
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent
_DEFAULT_BENCHMARK_STORAGE = 'var/benchmarks'
_BENCHMARK_STORAGE = 'file://{}'.format(
    (_REPO_ROOT / _DEFAULT_BENCHMARK_STORAGE).as_posix()
)


def _format_benchmark_storage(value: str) -> str:
    if not value:
        return _BENCHMARK_STORAGE
    if '://' in value:
        return value
    path = Path(value)
    if not path.is_absolute():
        path = _REPO_ROOT / value
    return 'file://{}'.format(path.as_posix())


def _ensure_benchmark_storage_env(storage: str) -> None:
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
    normalized = value.replace('\\', '/')
    return '/.benchmarks' in normalized or normalized.endswith('.benchmarks')


def _normalize_benchmark_session_storage(config, storage: str) -> None:
    session = getattr(config, '_benchmarksession', None)
    if session is None:
        return
    current = getattr(session, 'storage', None)
    if current is None:
        return
    current_path = getattr(current, 'path', None)
    if current_path is None:
        return
    if current_path.name != '.benchmarks':
        return
    if current_path.parent != _REPO_ROOT:
        return
    try:
        from pytest_benchmark.utils import load_storage
    except Exception:
        return
    session.storage = load_storage(
        storage,
        logger=session.logger,
        default_machine_id=session.machine_id,
        netrc=config.getoption('benchmark_netrc'),
    )
    if current_path.exists():
        shutil.rmtree(current_path, ignore_errors=True)


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config) -> None:
    if not hasattr(config.option, 'benchmark_storage'):
        return
    storage = config.option.benchmark_storage
    if not storage or _needs_storage_override(storage):
        storage = _format_benchmark_storage(config.getini('benchmark_storage'))
        config.option.benchmark_storage = storage
    _ensure_benchmark_storage_env(storage)


def pytest_sessionstart(session) -> None:
    config = session.config
    if not hasattr(config.option, 'benchmark_storage'):
        return
    storage = config.option.benchmark_storage
    if not storage or _needs_storage_override(storage):
        storage = _format_benchmark_storage(config.getini('benchmark_storage'))
        config.option.benchmark_storage = storage
    _normalize_benchmark_session_storage(config, storage)

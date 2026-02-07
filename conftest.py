"""Repository-level pytest configuration."""

import os
from pathlib import Path

import pytest

_DEFAULT_BENCHMARK_STORAGE = 'var/benchmarks'
_BENCHMARK_STORAGE = 'file://{}'.format(
    (Path(__file__).resolve().parent / _DEFAULT_BENCHMARK_STORAGE).as_posix()
)


def _format_benchmark_storage(value: str) -> str:
    if not value:
        return _BENCHMARK_STORAGE
    if '://' in value:
        return value
    path = Path(value)
    if not path.is_absolute():
        path = Path(__file__).resolve().parent / value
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


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config) -> None:
    if not hasattr(config.option, 'benchmark_storage'):
        return
    storage = config.option.benchmark_storage
    if not storage or _needs_storage_override(storage):
        storage = _format_benchmark_storage(config.getini('benchmark_storage'))
        config.option.benchmark_storage = storage
    _ensure_benchmark_storage_env(storage)

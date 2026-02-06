"""Repository-level pytest configuration."""

from pathlib import Path

import pytest

_BENCHMARK_STORAGE = 'file://{}'.format(
    (Path(__file__).resolve().parent / 'var' / 'benchmarks').as_posix()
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
        config.option.benchmark_storage = _BENCHMARK_STORAGE

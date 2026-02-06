"""Pytest configuration for benchmark runs."""

import pytest

_BENCHMARK_STORAGE = 'file://./var/reports/benchmarks'


def _needs_storage_override(value: str) -> bool:
    normalized = value.replace('\\', '/')
    return '/.benchmarks' in normalized or normalized.endswith('.benchmarks')


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config) -> None:
    storage = getattr(config.option, 'benchmark_storage', None)
    if not storage:
        return
    if _needs_storage_override(storage):
        config.option.benchmark_storage = _BENCHMARK_STORAGE

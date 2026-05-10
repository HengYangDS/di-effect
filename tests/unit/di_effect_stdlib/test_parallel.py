"""Tests for ``di_effect_stdlib.runtime.parallel``."""

# ============================================================================
# Imports
# ============================================================================

from typing import Set

import pytest

import di_effect_stdlib.runtime.parallel as parallel_module

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: object, module: object = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: object) -> object:
        return self._module


class DummyParallel:
    def __init__(self, **_kwargs: object) -> None:
        pass

    def __call__(self, tasks: object) -> object:
        results = []
        for task in tasks:
            results.append(task())
        return results


class DummyJoblib:
    def __init__(self) -> None:
        self.Parallel = lambda **_kwargs: DummyParallel()

    @staticmethod
    def delayed(func: object) -> object:
        def wrapper(*args: object, **kwargs: object) -> object:
            return lambda: func(*args, **kwargs)

        return wrapper


# ============================================================================
# Tests
# ============================================================================


def test_parallel_map_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parallel_module, '_JOBLIB', FakeOptional(False))
    values = parallel_module.parallel_map(lambda x: x + 1, [1, 2, 3])
    assert values == [2, 3, 4]


def test_parallel_map_joblib(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parallel_module, '_JOBLIB', FakeOptional(True, DummyJoblib()))
    values = parallel_module.parallel_map(lambda x: x * 2, [2, 3])
    assert values == [4, 6]


def test_parallel_call_joblib(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parallel_module, '_JOBLIB', FakeOptional(True, DummyJoblib()))
    funcs = [lambda: 1, lambda: 2]
    assert parallel_module.parallel_call(funcs) == [1, 2]


def test_parallel_chunks_joblib(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parallel_module, '_JOBLIB', FakeOptional(True, DummyJoblib()))

    def total(values: object) -> object:
        return sum(values)

    chunks = [(1, 2), (3, 4)]
    assert parallel_module.parallel_chunks(total, chunks) == [3, 7]


def test_available_cpu_count_prefers_process_affinity(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parallel_module.os, 'cpu_count', lambda: 64)
    monkeypatch.setattr(
        parallel_module.os,
        'sched_getaffinity',
        lambda _pid: set(range(5)),
        raising=False,
    )

    assert parallel_module.available_cpu_count() == 5


def test_available_cpu_count_falls_back_when_affinity_probe_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise_affinity(_pid: int) -> Set[int]:
        raise OSError('affinity unavailable')

    monkeypatch.setattr(parallel_module.os, 'cpu_count', lambda: 8)
    monkeypatch.setattr(parallel_module.os, 'sched_getaffinity', _raise_affinity, raising=False)

    assert parallel_module.available_cpu_count() == 8


def test_available_cpu_count_uses_positive_fallback_when_cpu_count_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(parallel_module.os, 'cpu_count', lambda: None)
    monkeypatch.setattr(parallel_module.os, 'sched_getaffinity', None, raising=False)

    assert parallel_module.available_cpu_count(fallback=3) == 3

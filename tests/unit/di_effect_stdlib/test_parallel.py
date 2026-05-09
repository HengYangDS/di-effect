"""Tests for ``di_effect_stdlib.runtime.parallel``."""

# ============================================================================
# Imports
# ============================================================================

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

"""Tests for optional joblib parallel helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_core.runtime.async_.parallel as parallel_module

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available, module=None):
        self.available = available
        self._module = module

    def require(self, _feature):
        return self._module


class DummyParallel:
    def __init__(self, **_kwargs):
        pass

    def __call__(self, tasks):
        results = []
        for task in tasks:
            results.append(task())
        return results


class DummyJoblib:
    def __init__(self):
        self.Parallel = lambda **_kwargs: DummyParallel()

    @staticmethod
    def delayed(func):
        def wrapper(*args, **kwargs):
            return lambda: func(*args, **kwargs)

        return wrapper


# ============================================================================
# Tests
# ============================================================================


def test_parallel_map_fallback(monkeypatch):
    monkeypatch.setattr(parallel_module, '_JOBLIB', FakeOptional(False))
    values = parallel_module.parallel_map(lambda x: x + 1, [1, 2, 3])
    assert values == [2, 3, 4]


def test_parallel_map_joblib(monkeypatch):
    monkeypatch.setattr(parallel_module, '_JOBLIB', FakeOptional(True, DummyJoblib()))
    values = parallel_module.parallel_map(lambda x: x * 2, [2, 3])
    assert values == [4, 6]


def test_parallel_call_joblib(monkeypatch):
    monkeypatch.setattr(parallel_module, '_JOBLIB', FakeOptional(True, DummyJoblib()))
    funcs = [lambda: 1, lambda: 2]
    assert parallel_module.parallel_call(funcs) == [1, 2]


def test_parallel_chunks_joblib(monkeypatch):
    monkeypatch.setattr(parallel_module, '_JOBLIB', FakeOptional(True, DummyJoblib()))

    def total(values):
        return sum(values)

    chunks = [(1, 2), (3, 4)]
    assert parallel_module.parallel_chunks(total, chunks) == [3, 7]

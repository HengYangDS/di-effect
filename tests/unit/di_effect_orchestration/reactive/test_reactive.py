"""Tests for di_effect_orchestration.reactive.reactive."""

# ============================================================================
# Imports
# ============================================================================

from collections import deque

import pytest

import di_effect_orchestration.reactive.reactive as reactive_module
from di_effect_orchestration.reactive.reactive import BackpressureStrategy
from di_effect_orchestration.reactive.reactive import apply_backpressure
from di_effect_orchestration.reactive.reactive import collect_observable
from di_effect_orchestration.reactive.reactive import to_observable

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available, module=None):
        self.available = available
        self._module = module

    def require(self, _feature=''):
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_apply_backpressure_buffer():
    buffer = deque([1], maxlen=None)
    accepted = apply_backpressure(buffer, 2, max_size=1, strategy=BackpressureStrategy.BUFFER)
    assert accepted is True
    assert list(buffer) == [1, 2]


def test_apply_backpressure_drop_oldest():
    buffer = deque([1], maxlen=None)
    accepted = apply_backpressure(buffer, 2, max_size=1, strategy=BackpressureStrategy.DROP_OLDEST)
    assert accepted is True
    assert list(buffer) == [2]


def test_apply_backpressure_drop_latest():
    buffer = deque([1], maxlen=None)
    accepted = apply_backpressure(buffer, 2, max_size=1, strategy=BackpressureStrategy.DROP_LATEST)
    assert accepted is False
    assert list(buffer) == [1]


def test_apply_backpressure_error():
    buffer = deque([1], maxlen=None)
    with pytest.raises(OverflowError):
        apply_backpressure(buffer, 2, max_size=1, strategy=BackpressureStrategy.ERROR)


def test_apply_backpressure_invalid_size():
    buffer = deque()
    with pytest.raises(ValueError):
        apply_backpressure(buffer, 1, max_size=0)


def test_apply_backpressure_unbounded():
    buffer = deque()
    accepted = apply_backpressure(buffer, 1, max_size=None)
    assert accepted is True
    assert list(buffer) == [1]


def test_apply_backpressure_invalid_strategy():
    buffer = deque([1], maxlen=None)
    with pytest.raises(ValueError):
        apply_backpressure(buffer, 2, max_size=1, strategy='bad')


def test_to_observable_fallback_and_collect(monkeypatch):
    monkeypatch.setattr(reactive_module, '_RX', FakeOptional(False))
    observable = to_observable([1, 2, 3])
    assert collect_observable(observable) == [1, 2, 3]


def test_to_observable_with_rx(monkeypatch):
    class FakeObservable:
        def __init__(self, items):
            self.items = list(items)

        def subscribe(self, on_next, on_error=None, on_completed=None):
            for item in self.items:
                on_next(item)
            if on_completed:
                on_completed()

    class FakeRx:
        @staticmethod
        def from_iterable(items):
            return FakeObservable(items)

    monkeypatch.setattr(reactive_module, '_RX', FakeOptional(True, FakeRx))
    observable = to_observable([4, 5])
    assert collect_observable(observable) == [4, 5]


def test_to_observable_missing_factory(monkeypatch):
    class FakeRx:
        from_iterable = None

    monkeypatch.setattr(reactive_module, '_RX', FakeOptional(True, FakeRx))
    with pytest.raises(AttributeError):
        to_observable([1])


def test_collect_observable_missing_subscribe():
    class BadObservable:
        pass

    with pytest.raises(AttributeError):
        collect_observable(BadObservable())


def test_collect_observable_error_path():
    class BadObservable:
        def subscribe(self, _on_next, on_error=None, on_completed=None):
            if on_error:
                on_error(RuntimeError('boom'))

    with pytest.raises(RuntimeError):
        collect_observable(BadObservable())


def test_simple_observable_error_without_handler():
    def generator():
        yield 1
        raise RuntimeError('boom')

    observable = reactive_module.SimpleObservable(generator())
    with pytest.raises(RuntimeError):
        observable.subscribe(lambda _value: None)


def test_simple_observable_error_with_handler():
    errors = []

    class BoomIterable:
        def __iter__(self):
            return self

        def __next__(self):
            raise RuntimeError('boom')

    def on_error(exc):
        errors.append(str(exc))

    observable = reactive_module.SimpleObservable(BoomIterable())
    observable.subscribe(lambda _value: None, on_error=on_error)
    assert errors == ['boom']


def test_simple_observable_on_completed():
    completed = []

    observable = reactive_module.SimpleObservable([1, 2])
    observable.subscribe(lambda _value: None, on_completed=lambda: completed.append(True))
    assert completed == [True]


def test_simple_observable_without_on_completed():
    observable = reactive_module.SimpleObservable([1, 2])
    observable.subscribe(lambda _value: None)

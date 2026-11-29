"""Tests for di_effect_orchestration.patterns.reactive."""

# ============================================================================
# Imports
# ============================================================================

from collections import deque

import pytest

import di_effect_orchestration.patterns.reactive as reactive_module
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_orchestration.patterns.reactive import BackpressureStrategy
from di_effect_orchestration.patterns.reactive import apply_backpressure
from di_effect_orchestration.patterns.reactive import collect_observable
from di_effect_orchestration.patterns.reactive import to_observable

# ============================================================================
# Fakes
# ============================================================================


class FakeOptional:
    def __init__(self, available: object, module: object = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: object = "") -> object:
        if not self.available:
            raise RuntimeError("missing dependency")
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_apply_backpressure_buffer() -> None:
    buffer = deque([1], maxlen=None)
    accepted = apply_backpressure(buffer, 2, max_size=1, strategy=BackpressureStrategy.BUFFER)
    assert accepted is True
    assert list(buffer) == [1, 2]


def test_apply_backpressure_drop_oldest() -> None:
    buffer = deque([1], maxlen=None)
    accepted = apply_backpressure(buffer, 2, max_size=1, strategy=BackpressureStrategy.DROP_OLDEST)
    assert accepted is True
    assert list(buffer) == [2]


def test_apply_backpressure_drop_latest() -> None:
    buffer = deque([1], maxlen=None)
    accepted = apply_backpressure(buffer, 2, max_size=1, strategy=BackpressureStrategy.DROP_LATEST)
    assert accepted is False
    assert list(buffer) == [1]


def test_apply_backpressure_error() -> None:
    buffer = deque([1], maxlen=None)
    with pytest.raises(OverflowError):
        apply_backpressure(buffer, 2, max_size=1, strategy=BackpressureStrategy.ERROR)


def test_apply_backpressure_invalid_size() -> None:
    buffer = deque()
    with pytest.raises(ValueError):
        apply_backpressure(buffer, 1, max_size=0)


def test_apply_backpressure_unbounded() -> None:
    buffer = deque()
    accepted = apply_backpressure(buffer, 1, max_size=None)
    assert accepted is True
    assert list(buffer) == [1]


def test_apply_backpressure_invalid_strategy() -> None:
    buffer = deque([1], maxlen=None)
    with pytest.raises(ValueError):
        apply_backpressure(buffer, 2, max_size=1, strategy="bad")


def test_to_observable_fallback_and_collect(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(reactive_module, "_RX", FakeOptional(False))
    observable = to_observable([1, 2, 3])
    assert collect_observable(observable) == [1, 2, 3]


def test_to_observable_with_rx(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeObservable:
        def __init__(self, items: object) -> None:
            self.items = list(items)

        def subscribe(
            self, on_next: object, on_error: object = None, on_completed: object = None
        ) -> None:
            for item in self.items:
                on_next(item)
            if on_completed:
                on_completed()

    class FakeRx:
        @staticmethod
        def from_iterable(items: object) -> object:
            return FakeObservable(items)

    monkeypatch.setattr(reactive_module, "_RX", FakeOptional(True, FakeRx))
    observable = to_observable([4, 5])
    assert collect_observable(observable) == [4, 5]


def test_to_observable_missing_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeRx:
        from_iterable = None

    monkeypatch.setattr(reactive_module, "_RX", FakeOptional(True, FakeRx))
    with pytest.raises(AttributeError):
        to_observable([1])


def test_collect_observable_missing_subscribe() -> None:
    class BadObservable:
        pass

    with pytest.raises(AttributeError):
        collect_observable(BadObservable())


def test_collect_observable_error_path() -> None:
    class BadObservable:
        def subscribe(
            self, _on_next: object, on_error: object = None, on_completed: object = None
        ) -> None:
            if on_error:
                on_error(RuntimeError("boom"))

    with pytest.raises(RuntimeError):
        collect_observable(BadObservable())


def test_simple_observable_error_without_handler() -> None:
    def generator() -> None:
        yield 1
        raise RuntimeError("boom")

    observable = reactive_module.SimpleObservable(generator())
    with pytest.raises(RuntimeError):
        observable.subscribe(lambda _value: None)


def test_simple_observable_error_with_handler() -> None:
    errors = []

    class BoomIterable:
        def __iter__(self) -> object:
            return self

        def __next__(self) -> None:
            raise RuntimeError("boom")

    def on_error(exc: object) -> None:
        errors.append(str(exc))

    observable = reactive_module.SimpleObservable(BoomIterable())
    observable.subscribe(lambda _value: None, on_error=on_error)
    assert errors == ["boom"]


def test_simple_observable_on_completed() -> None:
    completed = []

    observable = reactive_module.SimpleObservable([1, 2])
    observable.subscribe(lambda _value: None, on_completed=lambda: completed.append(True))
    assert completed == [True]


def test_simple_observable_without_on_completed() -> None:
    observable = reactive_module.SimpleObservable([1, 2])
    observable.subscribe(lambda _value: None)


def test_simple_observable_hands_on_error_what_safe_capture_takes() -> None:
    class Plain(Exception):
        pass

    def generator(error: Exception) -> object:
        yield 1
        raise error

    errors: list[Exception] = []
    reactive_module.SimpleObservable(generator(Plain("p"))).subscribe(
        lambda _value: None, on_error=errors.append
    )
    assert [type(error) for error in errors] == [Plain]
    with pytest.raises(ContractError):
        reactive_module.SimpleObservable(generator(ContractError("c"))).subscribe(
            lambda _value: None, on_error=errors.append
        )

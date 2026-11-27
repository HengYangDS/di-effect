"""Tests for ``di_effect_core.runtime.resilience``."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from typing import NoReturn

import pytest

import di_effect_core.runtime.resilience as resilience_module
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _use_fake_tenacity(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(resilience_module, "_TENACITY", _FakeOptional())


# ============================================================================
# Private Helpers
# ============================================================================


class _FakeAttempt:
    def __enter__(self) -> object:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> object:
        return exc_type is not None


class _FakeRetrying:
    def __init__(self, **_kwargs: object) -> None:
        pass

    def __iter__(self) -> object:
        return iter((_FakeAttempt(), _FakeAttempt(), _FakeAttempt()))


class _FakeAsyncRetrying:
    def __init__(self, **_kwargs: object) -> None:
        self._attempts = [_FakeAttempt(), _FakeAttempt()]

    def __aiter__(self) -> object:
        return self

    async def __anext__(self) -> object:
        if not self._attempts:
            raise StopAsyncIteration
        return self._attempts.pop(0)


class _FakeTenacity:
    AsyncRetrying = _FakeAsyncRetrying
    Retrying = _FakeRetrying

    class wait_exponential:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

    class wait_fixed:
        def __init__(self, value: object) -> None:
            self.value = value

    @staticmethod
    def retry_if_exception_type(value: object) -> object:
        return value

    @staticmethod
    def stop_after_attempt(value: object) -> object:
        return value


class _FakeOptional:
    available = True

    def require(self, _feature: object) -> object:
        return _FakeTenacity


class _EmptyRetrying:
    def __init__(self, **_kwargs: object) -> None:
        pass

    def __iter__(self) -> object:
        return iter(())


class _EmptyAsyncRetrying:
    def __init__(self, **_kwargs: object) -> None:
        pass

    def __aiter__(self) -> object:
        return self

    async def __anext__(self) -> None:
        raise StopAsyncIteration


class _EmptyTenacity(_FakeTenacity):
    Retrying = _EmptyRetrying
    AsyncRetrying = _EmptyAsyncRetrying


class _EmptyOptional(_FakeOptional):
    def require(self, _feature: object) -> object:
        return _EmptyTenacity


# ============================================================================
# Tests
# ============================================================================


def test_circuit_breaker_opens() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=1000.0,
        expected_exception=ValueError,
    )
    calls = {"count": 0}

    def boom() -> NoReturn:
        calls["count"] += 1
        raise ValueError("boom")

    protected = breaker.protect(boom)

    with pytest.raises(ValueError):
        protected()
    assert breaker.state == "open"

    with pytest.raises(Exception, match="Circuit breaker is OPEN"):
        protected()

    assert calls["count"] == 1


def test_circuit_breaker_recovers() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    calls = {"count": 0}

    def flaky() -> str:
        calls["count"] += 1
        if calls["count"] == 1:
            raise ValueError("boom")
        return "ok"

    protected = breaker.protect(flaky)
    with pytest.raises(ValueError):
        protected()

    assert breaker.state == "open"
    assert protected() == "ok"
    assert breaker.state == "closed"


def test_circuit_breaker_half_open_and_threshold() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=2,
        recovery_timeout=1000.0,
        expected_exception=ValueError,
    )

    def boom() -> NoReturn:
        raise ValueError("boom")

    protected = breaker.protect(boom)
    with pytest.raises(ValueError):
        protected()
    assert breaker.state == "closed"
    assert breaker.failure_count == 1

    breaker.state = "half_open"
    assert breaker._should_allow_request() is True


def test_retry_strategy_fixed_wait() -> None:
    strategy = resilience_module.RetryStrategy(wait_strategy="fixed", wait_min=0.0)
    kwargs = strategy.to_tenacity_kwargs()
    assert type(kwargs["wait"]).__name__ == "wait_fixed"

    default_strategy = resilience_module.RetryStrategy()
    default_kwargs = default_strategy.to_tenacity_kwargs()
    assert type(default_kwargs["wait"]).__name__ == "wait_exponential"


def test_retry_strategy_normalizes_retry_on() -> None:
    strategy = resilience_module.RetryStrategy(retry_on=None)
    assert strategy.retry_on == (Exception,)

    custom = resilience_module.RetryStrategy(retry_on=(ValueError,))
    assert custom.retry_on == (ValueError,)


def test_retry_sync_and_effect() -> None:
    calls = {"count": 0}

    @resilience_module.retry(attempts=3, wait_strategy="fixed", wait_min=0.0)
    def flaky() -> str:
        calls["count"] += 1
        if calls["count"] < 3:
            raise ValueError("boom")
        return "ok"

    assert flaky() == "ok"
    assert calls["count"] == 3

    effect_calls = {"count": 0}

    def runner(_ctx: object) -> object:
        effect_calls["count"] += 1
        if effect_calls["count"] < 2:
            return Failure(ValueError("boom"))
        return Success("ok")

    wrapped = resilience_module.retry(
        attempts=3,
        wait_strategy="fixed",
        wait_min=0.0,
        retry_on=(ValueError,),
    )(Effect(runner))
    result = wrapped.run({})
    assert result.is_success()


@pytest.mark.asyncio
async def test_retry_async_wrapper() -> None:
    calls = {"count": 0}

    @resilience_module.retry(attempts=2, wait_strategy="fixed", wait_min=0.0)
    async def flaky() -> str:
        calls["count"] += 1
        if calls["count"] == 1:
            raise ValueError("boom")
        return "ok"

    assert await flaky() == "ok"
    assert calls["count"] == 2


def test_retry_sync_no_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(resilience_module, "_TENACITY", _EmptyOptional())

    @resilience_module.retry(attempts=1)
    def work() -> str:
        return "ok"

    assert work() is None


@pytest.mark.asyncio
async def test_retry_async_no_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(resilience_module, "_TENACITY", _EmptyOptional())

    @resilience_module.retry(attempts=1)
    async def work() -> str:
        return "ok"

    assert await work() is None


def test_timeout_sync_rejected() -> None:
    wrapped = resilience_module.with_timeout(0.1)(lambda: None)
    with pytest.raises(TypeError):
        wrapped()


@pytest.mark.asyncio
async def test_timeout_async() -> None:
    @resilience_module.with_timeout(0.01)
    async def slow() -> str:
        await asyncio.sleep(0.05)
        return "ok"

    with pytest.raises(TimeoutError):
        await slow()


@pytest.mark.asyncio
async def test_circuit_breaker_async_paths() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=1000.0,
        expected_exception=ValueError,
    )
    calls = {"count": 0}

    @breaker.protect
    async def boom() -> NoReturn:
        calls["count"] += 1
        raise ValueError("boom")

    with pytest.raises(ValueError):
        await boom()

    breaker.last_failure_time = None
    breaker.state = "open"
    with pytest.raises(Exception, match="Circuit breaker is OPEN"):
        await boom()

    assert calls["count"] == 1


@pytest.mark.asyncio
async def test_circuit_breaker_async_success() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=1000.0,
        expected_exception=ValueError,
    )

    @breaker.protect
    async def ok() -> str:
        return "ok"

    assert await ok() == "ok"
    assert breaker.state == "closed"


def test_guard_noop_callable() -> None:
    def add(value: object) -> object:
        return value + 1

    guarded = resilience_module.guard()(add)
    assert guarded(1) == 2


@pytest.mark.asyncio
async def test_guard_async_timeout() -> None:
    @resilience_module.guard(timeout_s=0.01)
    async def slow() -> str:
        await asyncio.sleep(0.05)
        return "ok"

    with pytest.raises(TimeoutError):
        await slow()


def test_guard_retry_bulkhead_circuit() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=2,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    calls = {"count": 0}

    @resilience_module.guard(
        retry=resilience_module.RetryStrategy(attempts=2, wait_strategy="fixed", wait_min=0.0),
        bulkhead_max=1,
        circuit_breaker=breaker,
    )
    def flaky() -> str:
        calls["count"] += 1
        if calls["count"] == 1:
            raise ValueError("boom")
        return "ok"

    assert flaky() == "ok"
    assert calls["count"] == 2


def test_guard_effect_timeout_rejected() -> None:
    effect = Effect(lambda _ctx: Success("ok"))
    with pytest.raises(TypeError):
        resilience_module.guard(timeout_s=0.1)(effect)


def test_guard_effect_retry_bulkhead() -> None:
    calls = {"count": 0}

    def runner(_ctx: object) -> object:
        calls["count"] += 1
        if calls["count"] == 1:
            return Failure(ValueError("boom"))
        return Success("ok")

    effect = Effect(runner)
    guarded = resilience_module.guard(
        retry=resilience_module.RetryStrategy(attempts=2, wait_strategy="fixed", wait_min=0.0),
        bulkhead_max=1,
    )(effect)
    result = guarded.run({})
    assert result.is_success()


def test_guard_effect_circuit_success() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    effect = Effect(lambda _ctx: Success("ok"))
    guarded = resilience_module.guard(circuit_breaker=breaker)(effect)
    result = guarded.run({})
    assert result.is_success()


def test_guard_effect_circuit_non_matching_error() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    effect = Effect(lambda _ctx: Failure(RuntimeError("boom")))
    guarded = resilience_module.guard(circuit_breaker=breaker)(effect)
    result = guarded.run({})
    assert result.is_failure()


def test_guard_effect_circuit_matching_error() -> None:
    breaker = resilience_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    effect = Effect(lambda _ctx: Failure(ValueError("boom")))
    guarded = resilience_module.guard(circuit_breaker=breaker)(effect)
    with pytest.raises(ValueError):
        guarded.run({})

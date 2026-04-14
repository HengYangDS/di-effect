"""Tests for resilience helpers."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

import di_effect_core.runtime.resilience.bulkhead as bulkhead_module
import di_effect_core.runtime.resilience.circuit_breaker.core as breaker_module
import di_effect_core.runtime.resilience.circuit_breaker.state as breaker_state
import di_effect_core.runtime.resilience.guard as guard_module
import di_effect_core.runtime.resilience.retry as retry_module
import di_effect_core.runtime.resilience.timeout as timeout_module
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Tests
# ============================================================================


def test_bulkhead_sync():
    @bulkhead_module.bulkhead(max_concurrent=2)
    def add(value):
        return value + 1

    assert add(1) == 2


@pytest.mark.asyncio
async def test_bulkhead_async():
    @bulkhead_module.bulkhead(max_concurrent=2)
    async def add(value):
        await asyncio.sleep(0)
        return value + 1

    assert await add(1) == 2


@pytest.mark.asyncio
async def test_bulkhead_async_loop_fallback(monkeypatch):
    loop = asyncio.get_event_loop()
    if hasattr(asyncio, 'get_running_loop'):
        monkeypatch.setattr(
            asyncio,
            'get_running_loop',
            lambda: (_ for _ in ()).throw(AttributeError()),
        )
    monkeypatch.setattr(asyncio, 'get_event_loop', lambda: loop)

    @bulkhead_module.bulkhead(max_concurrent=1)
    async def add(value):
        return value + 1

    assert await add(1) == 2
    assert await add(2) == 3


def test_circuit_breaker_opens():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=1000.0,
        expected_exception=ValueError,
    )
    calls = {'count': 0}

    def boom():
        calls['count'] += 1
        raise ValueError('boom')

    protected = breaker.protect(boom)

    with pytest.raises(ValueError):
        protected()
    assert breaker.state == breaker_state.CircuitBreakerState.OPEN

    with pytest.raises(Exception):
        protected()

    assert calls['count'] == 1


def test_circuit_breaker_recovers():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    calls = {'count': 0}

    def flaky():
        calls['count'] += 1
        if calls['count'] == 1:
            raise ValueError('boom')
        return 'ok'

    protected = breaker.protect(flaky)
    with pytest.raises(ValueError):
        protected()

    assert breaker.state == breaker_state.CircuitBreakerState.OPEN
    assert protected() == 'ok'
    assert breaker.state == breaker_state.CircuitBreakerState.CLOSED


def test_circuit_breaker_half_open_and_threshold():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=2,
        recovery_timeout=1000.0,
        expected_exception=ValueError,
    )

    def boom():
        raise ValueError('boom')

    protected = breaker.protect(boom)
    with pytest.raises(ValueError):
        protected()
    assert breaker.state == breaker_state.CircuitBreakerState.CLOSED
    assert breaker.failure_count == 1

    breaker.state = breaker_state.CircuitBreakerState.HALF_OPEN
    assert breaker._should_allow_request() is True


def test_retry_strategy_fixed_wait():
    strategy = retry_module.RetryStrategy(wait_strategy='fixed', wait_min=0.0)
    kwargs = strategy.to_tenacity_kwargs()
    assert type(kwargs['wait']).__name__ == 'wait_fixed'

    default_strategy = retry_module.RetryStrategy()
    default_kwargs = default_strategy.to_tenacity_kwargs()
    assert type(default_kwargs['wait']).__name__ == 'wait_exponential'


def test_retry_strategy_normalizes_retry_on():
    strategy = retry_module.RetryStrategy(retry_on=None)
    assert strategy.retry_on == (Exception,)

    custom = retry_module.RetryStrategy(retry_on=(ValueError,))
    assert custom.retry_on == (ValueError,)


def test_retry_sync_and_effect():
    calls = {'count': 0}

    @retry_module.retry(attempts=3, wait_strategy='fixed', wait_min=0.0)
    def flaky():
        calls['count'] += 1
        if calls['count'] < 3:
            raise ValueError('boom')
        return 'ok'

    assert flaky() == 'ok'
    assert calls['count'] == 3

    effect_calls = {'count': 0}

    def runner(_ctx):
        effect_calls['count'] += 1
        if effect_calls['count'] < 2:
            return Failure(ValueError('boom'))
        return Success('ok')

    wrapped = retry_module.retry(
        attempts=3, wait_strategy='fixed', wait_min=0.0, retry_on=(ValueError,)
    )(Effect(runner))
    result = wrapped.run({})
    assert result.is_success()


@pytest.mark.asyncio
async def test_retry_async_wrapper():
    calls = {'count': 0}

    @retry_module.retry(attempts=2, wait_strategy='fixed', wait_min=0.0)
    async def flaky():
        calls['count'] += 1
        if calls['count'] == 1:
            raise ValueError('boom')
        return 'ok'

    assert await flaky() == 'ok'
    assert calls['count'] == 2


def test_retry_sync_no_attempts(monkeypatch):
    class EmptyRetrying:
        def __init__(self, **_kwargs):
            pass

        def __iter__(self):
            return iter(())

    monkeypatch.setattr(retry_module, 'Retrying', EmptyRetrying)

    @retry_module.retry(attempts=1)
    def work():
        return 'ok'

    assert work() is None


@pytest.mark.asyncio
async def test_retry_async_no_attempts(monkeypatch):
    class EmptyAsyncRetrying:
        def __init__(self, **_kwargs):
            pass

        def __aiter__(self):
            return self

        async def __anext__(self):
            raise StopAsyncIteration

    monkeypatch.setattr(retry_module, 'AsyncRetrying', EmptyAsyncRetrying)

    @retry_module.retry(attempts=1)
    async def work():
        return 'ok'

    assert await work() is None


def test_timeout_sync_rejected():
    wrapped = timeout_module.with_timeout(0.1)(lambda: None)
    with pytest.raises(TypeError):
        wrapped()


@pytest.mark.asyncio
async def test_timeout_async():
    @timeout_module.with_timeout(0.01)
    async def slow():
        await asyncio.sleep(0.05)
        return 'ok'

    with pytest.raises(TimeoutError):
        await slow()


@pytest.mark.asyncio
async def test_circuit_breaker_async_paths():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=1000.0,
        expected_exception=ValueError,
    )
    calls = {'count': 0}

    @breaker.protect
    async def boom():
        calls['count'] += 1
        raise ValueError('boom')

    with pytest.raises(ValueError):
        await boom()

    breaker.last_failure_time = None
    breaker.state = breaker_state.CircuitBreakerState.OPEN
    with pytest.raises(Exception):
        await boom()

    assert calls['count'] == 1


@pytest.mark.asyncio
async def test_circuit_breaker_async_success():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=1000.0,
        expected_exception=ValueError,
    )

    @breaker.protect
    async def ok():
        return 'ok'

    assert await ok() == 'ok'
    assert breaker.state == breaker_state.CircuitBreakerState.CLOSED


def test_guard_noop_callable():
    def add(value):
        return value + 1

    guarded = guard_module.guard()(add)
    assert guarded(1) == 2


@pytest.mark.asyncio
async def test_guard_async_timeout():
    @guard_module.guard(timeout_s=0.01)
    async def slow():
        await asyncio.sleep(0.05)
        return 'ok'

    with pytest.raises(TimeoutError):
        await slow()


def test_guard_retry_bulkhead_circuit():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=2,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    calls = {'count': 0}

    @guard_module.guard(
        retry=retry_module.RetryStrategy(attempts=2, wait_strategy='fixed', wait_min=0.0),
        bulkhead_max=1,
        circuit_breaker=breaker,
    )
    def flaky():
        calls['count'] += 1
        if calls['count'] == 1:
            raise ValueError('boom')
        return 'ok'

    assert flaky() == 'ok'
    assert calls['count'] == 2


def test_guard_effect_timeout_rejected():
    effect = Effect(lambda _ctx: Success('ok'))
    with pytest.raises(TypeError):
        guard_module.guard(timeout_s=0.1)(effect)


def test_guard_effect_retry_bulkhead():
    calls = {'count': 0}

    def runner(_ctx):
        calls['count'] += 1
        if calls['count'] == 1:
            return Failure(ValueError('boom'))
        return Success('ok')

    effect = Effect(runner)
    guarded = guard_module.guard(
        retry=retry_module.RetryStrategy(attempts=2, wait_strategy='fixed', wait_min=0.0),
        bulkhead_max=1,
    )(effect)
    result = guarded.run({})
    assert result.is_success()


def test_guard_effect_circuit_success():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    effect = Effect(lambda _ctx: Success('ok'))
    guarded = guard_module.guard(circuit_breaker=breaker)(effect)
    result = guarded.run({})
    assert result.is_success()


def test_guard_effect_circuit_non_matching_error():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    effect = Effect(lambda _ctx: Failure(RuntimeError('boom')))
    guarded = guard_module.guard(circuit_breaker=breaker)(effect)
    result = guarded.run({})
    assert result.is_failure()


def test_guard_effect_circuit_matching_error():
    breaker = breaker_module.CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.0,
        expected_exception=ValueError,
    )
    effect = Effect(lambda _ctx: Failure(ValueError('boom')))
    guarded = guard_module.guard(circuit_breaker=breaker)(effect)
    with pytest.raises(ValueError):
        guarded.run({})

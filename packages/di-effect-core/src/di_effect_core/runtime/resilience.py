"""Runtime resilience policies.

Responsibility: Provide retry, timeout, circuit-breaker, and guard wrappers for runtime flows.
Usage: Use to compose operational resilience around callables or Effect values.
Boundary: No provider-specific client integrations.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import time
from typing import Awaitable
from typing import Callable
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union
from typing import cast

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.concurrency.asyncio import bulkhead
from di_effect_core.optional.probes import core_optional_dependency
from di_effect_core.optional.registry import DEPENDENCY_TENACITY
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.predicates import is_result_instance
from di_effect_core.runtime.effect import Effect
from di_effect_core.runtime.wrapping import wraps_async_only
from di_effect_core.runtime.wrapping import wraps_async_or_sync

# ============================================================================
# Types and Constants
# ============================================================================

_TENACITY = core_optional_dependency(DEPENDENCY_TENACITY)
_CIRCUIT_BREAKER_CLOSED = 'closed'
_CIRCUIT_BREAKER_OPEN = 'open'
_CIRCUIT_BREAKER_HALF_OPEN = 'half_open'

# ============================================================================
# Public API
# ============================================================================


@frozen
class RetryStrategy:
    """Configuration for retry behavior."""

    attempts: int = 3
    wait_strategy: str = 'exponential'
    wait_min: float = 1.0
    wait_max: float = 10.0
    wait_multiplier: float = 1.0
    retry_on: Tuple[Type[Exception], ...] = field(
        default=(Exception,),
        converter=lambda value: (
            (Exception,) if value is None else tuple(cast(Tuple[Type[Exception], ...], value))
        ),
    )

    def to_tenacity_kwargs(self) -> dict:
        """Build Tenacity retry configuration kwargs."""
        tenacity = _TENACITY.require('runtime.retry')
        kwargs = {
            'stop': tenacity.stop_after_attempt(self.attempts),
            'retry': tenacity.retry_if_exception_type(self.retry_on),
            'reraise': True,
        }
        if self.wait_strategy == 'exponential':
            kwargs['wait'] = tenacity.wait_exponential(
                multiplier=self.wait_multiplier,
                min=self.wait_min,
                max=self.wait_max,
            )
        else:
            kwargs['wait'] = tenacity.wait_fixed(self.wait_min)
        return kwargs


class CircuitBreaker:
    """Circuit breaker pattern implementation."""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception,
    ) -> None:
        """Initialize circuit breaker."""
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.state = _CIRCUIT_BREAKER_CLOSED
        self.failure_count = 0
        self.last_failure_time = None

    def _should_allow_request(self) -> bool:
        """Check if a request should be allowed."""
        if self.state == _CIRCUIT_BREAKER_CLOSED:
            return True
        if self.state == _CIRCUIT_BREAKER_OPEN:
            if self.last_failure_time is None:
                return False
            elapsed = time.monotonic() - self.last_failure_time
            if elapsed >= self.recovery_timeout:
                self.state = _CIRCUIT_BREAKER_HALF_OPEN
                return True
            return False
        return True

    def _record_success(self) -> None:
        """Record a successful request."""
        self.failure_count = 0
        self.state = _CIRCUIT_BREAKER_CLOSED

    def _record_failure(self) -> None:
        """Record a failed request."""
        self.failure_count += 1
        self.last_failure_time = time.monotonic()
        if self.failure_count >= self.failure_threshold:
            self.state = _CIRCUIT_BREAKER_OPEN

    def _ensure_request_allowed(self) -> None:
        """Ensure the current request is allowed."""
        if not self._should_allow_request():
            raise _CircuitBreakerOpenError('Circuit breaker is OPEN')

    def protect(self, func: Callable[..., object]) -> Callable[..., object]:
        """Protect a callable with circuit-breaker checks."""

        async def async_handler(*args: object, **kwargs: object) -> object:
            self._ensure_request_allowed()
            try:
                async_func = cast(Callable[..., Awaitable[object]], func)
                result = await async_func(*args, **kwargs)
                self._record_success()
                return result
            except self.expected_exception:
                self._record_failure()
                raise

        def sync_handler(*args: object, **kwargs: object) -> object:
            self._ensure_request_allowed()
            try:
                result = func(*args, **kwargs)
                self._record_success()
                return result
            except self.expected_exception:
                self._record_failure()
                raise

        return wraps_async_or_sync(
            func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='runtime.circuit_breaker',
        )


def retry(
    attempts: int = 3,
    wait_strategy: str = 'exponential',
    wait_min: float = 1.0,
    wait_max: float = 10.0,
    wait_multiplier: float = 1.0,
    retry_on: Optional[Tuple[Type[Exception], ...]] = None,
) -> Callable:
    """Build a retry decorator for callables or Effect values."""
    retry_on_types = (Exception,) if retry_on is None else retry_on
    strategy = RetryStrategy(
        attempts=attempts,
        wait_strategy=wait_strategy,
        wait_min=wait_min,
        wait_max=wait_max,
        wait_multiplier=wait_multiplier,
        retry_on=retry_on_types,
    )

    def decorator(
        func: Union[Callable[..., object], Effect],
    ) -> Union[Callable[..., object], Effect]:
        if isinstance(func, Effect):
            return _wrap_effect(func, strategy)
        callable_func = _require_retry_callable(func)
        async_callable = cast(Callable[..., Awaitable[object]], callable_func)
        tenacity_kwargs = strategy.to_tenacity_kwargs()
        tenacity = _TENACITY.require('runtime.retry')

        async def async_handler(*args: object, **kwargs: object) -> object:
            async for attempt in tenacity.AsyncRetrying(**tenacity_kwargs):
                with attempt:
                    return await async_callable(*args, **kwargs)
            return None

        def sync_handler(*args: object, **kwargs: object) -> object:
            for attempt in tenacity.Retrying(**tenacity_kwargs):
                with attempt:
                    return callable_func(*args, **kwargs)
            return None

        return wraps_async_or_sync(
            callable_func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='runtime.retry',
        )

    return decorator


def with_timeout(seconds: float) -> Callable:
    """Add a timeout to an async callable."""

    def decorator(func: Callable[..., object]) -> Callable[..., object]:
        async_func = cast(Callable[..., Awaitable[object]], func)

        async def async_handler(*args: object, **kwargs: object) -> object:
            try:
                return await asyncio.wait_for(async_func(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError as exc:
                msg = f'Operation timed out after {seconds} seconds'
                raise TimeoutError(msg) from exc

        return wraps_async_only(
            func,
            async_handler=async_handler,
            feature='runtime.timeout',
        )

    return decorator


def guard(
    *,
    retry: Optional[RetryStrategy] = None,
    timeout_s: Optional[float] = None,
    bulkhead_max: Optional[int] = None,
    circuit_breaker: Optional[CircuitBreaker] = None,
) -> Callable[[object], object]:
    """Apply a composed resilience guard chain."""

    def decorator(target: object) -> object:
        if isinstance(target, Effect):
            if timeout_s is not None:
                raise TypeError('timeout guard only supports async callables')
            return _apply_effect_guards(target, retry, bulkhead_max, circuit_breaker)
        if not callable(target):
            raise TypeError('guard expected a callable or Effect target')
        return _apply_callable_guards(
            cast(Callable[..., object], target),
            retry,
            timeout_s,
            bulkhead_max,
            circuit_breaker,
        )

    return decorator


# ============================================================================
# Private Helpers
# ============================================================================


class _CircuitBreakerOpenError(Exception):
    """Raised when a circuit breaker is open."""


def _require_retry_callable(func: object) -> Callable[..., object]:
    """Return a callable retry target after excluding ``Effect`` values."""
    if isinstance(func, Effect):
        raise TypeError('retry decorator expected a callable target')
    if not callable(func):
        raise TypeError('retry decorator expected a callable target')
    return cast(Callable[..., object], func)


def _wrap_effect(effect: Effect, strategy: RetryStrategy) -> Effect:
    """Wrap an Effect with retry handling."""
    tenacity_kwargs = strategy.to_tenacity_kwargs()
    tenacity = _TENACITY.require('runtime.retry')

    def runner(ctx: object) -> object:
        for attempt in tenacity.Retrying(**tenacity_kwargs):
            with attempt:
                result = effect.run(ctx)
                if (
                    is_result_instance(result)
                    and isinstance(result, Failure)
                    and isinstance(result.error, Exception)
                    and isinstance(result.error, strategy.retry_on)
                ):
                    raise result.error
                return result
        raise RuntimeError('Retrying yielded no attempts')  # pragma: no cover

    return Effect(cast(Callable[[object], Result[Exception, object]], runner))


def _apply_callable_guards(
    func: Callable[..., object],
    retry_policy: Optional[RetryStrategy],
    timeout_s: Optional[float],
    bulkhead_max: Optional[int],
    circuit_breaker: Optional[CircuitBreaker],
) -> Callable[..., object]:
    wrapped = func
    if timeout_s is not None:
        wrapped = with_timeout(timeout_s)(wrapped)
    if retry_policy is not None:
        wrapped = cast(Callable[..., object], _apply_retry(wrapped, retry_policy))
    if bulkhead_max is not None:
        wrapped = cast(Callable[..., object], bulkhead(bulkhead_max)(wrapped))
    if circuit_breaker is not None:
        wrapped = circuit_breaker.protect(wrapped)
    return wrapped


def _apply_effect_guards(
    effect: Effect,
    retry_policy: Optional[RetryStrategy],
    bulkhead_max: Optional[int],
    circuit_breaker: Optional[CircuitBreaker],
) -> Effect:
    wrapped = effect
    if retry_policy is not None:
        wrapped = cast(Effect, _apply_retry(wrapped, retry_policy))
    if bulkhead_max is not None:
        wrapped = _wrap_effect_bulkhead(wrapped, bulkhead_max)
    if circuit_breaker is not None:
        wrapped = _wrap_effect_circuit(wrapped, circuit_breaker)
    return wrapped


def _apply_retry(target: object, strategy: RetryStrategy) -> object:
    return retry(
        attempts=strategy.attempts,
        wait_strategy=strategy.wait_strategy,
        wait_min=strategy.wait_min,
        wait_max=strategy.wait_max,
        wait_multiplier=strategy.wait_multiplier,
        retry_on=strategy.retry_on,
    )(target)


def _wrap_effect_bulkhead(effect: Effect, max_concurrent: int) -> Effect:
    def run(ctx: object) -> object:
        return effect.run(ctx)

    guarded = bulkhead(max_concurrent)(run)
    return Effect(cast(Callable[[object], Result[Exception, object]], guarded))


def _wrap_effect_circuit(effect: Effect, breaker: CircuitBreaker) -> Effect:
    def runner(ctx: object) -> object:
        def call() -> object:
            result = effect.run(ctx)
            if is_result_instance(result) and isinstance(result, Failure):
                error = result.error
                if isinstance(error, breaker.expected_exception):
                    raise error
            return result

        protected = breaker.protect(call)
        return protected()

    return Effect(cast(Callable[[object], Result[Exception, object]], runner))

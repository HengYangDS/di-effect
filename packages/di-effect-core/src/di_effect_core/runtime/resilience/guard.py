"""Unified guard chain for resilience helpers.

Responsibility: Compose multiple resilience guards into a single chain.
Usage: Use to apply bulkhead/timeout/retry/circuit-breaker in order.
Boundary: No individual guard implementations.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional

import di_effect_core.runtime.resilience.bulkhead as bulkhead_module
import di_effect_core.runtime.resilience.circuit_breaker.core as breaker_module
import di_effect_core.runtime.resilience.retry as retry_module
import di_effect_core.runtime.resilience.timeout as timeout_module
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.result_predicates import is_result_instance
from di_effect_core.runtime.effect import Effect

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'guard',
]

# ============================================================================
# Public API
# ============================================================================


def guard(
    *,
    retry: Optional[retry_module.RetryStrategy] = None,
    timeout_s: Optional[float] = None,
    bulkhead_max: Optional[int] = None,
    circuit_breaker: Optional[breaker_module.CircuitBreaker] = None,
) -> Callable[[Any], Any]:
    """Apply a composed resilience guard chain.

    Args:
        retry (Optional[retry_module.RetryStrategy]): Input retry.
        timeout_s (Optional[float]): Input timeout s.
        bulkhead_max (Optional[int]): Input bulkhead max.
        circuit_breaker (Optional[breaker_module.CircuitBreaker]): Input circuit breaker.

    Returns:
        Callable[[Any], Any]: Computed result.
    """

    def decorator(target: Any) -> Any:
        if isinstance(target, Effect):
            if timeout_s is not None:
                raise TypeError('timeout guard only supports async callables')
            return _apply_effect_guards(target, retry, bulkhead_max, circuit_breaker)
        return _apply_callable_guards(target, retry, timeout_s, bulkhead_max, circuit_breaker)

    return decorator


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_callable_guards(
    func: Callable[..., Any],
    retry: Optional[retry_module.RetryStrategy],
    timeout_s: Optional[float],
    bulkhead_max: Optional[int],
    circuit_breaker: Optional[breaker_module.CircuitBreaker],
) -> Callable[..., Any]:
    """Apply callable guards.

    Args:
        func (Callable[..., Any]): Input func.
        retry (Optional[retry_module.RetryStrategy]): Input retry.
        timeout_s (Optional[float]): Input timeout s.
        bulkhead_max (Optional[int]): Input bulkhead max.
        circuit_breaker (Optional[breaker_module.CircuitBreaker]): Input circuit breaker.

    Returns:
        Callable[..., Any]: Computed result.
    """
    wrapped: Callable[..., Any] = func
    if timeout_s is not None:
        wrapped = timeout_module.with_timeout(timeout_s)(wrapped)
    if retry is not None:
        wrapped = _apply_retry(wrapped, retry)
    if bulkhead_max is not None:
        wrapped = bulkhead_module.bulkhead(bulkhead_max)(wrapped)
    if circuit_breaker is not None:
        wrapped = circuit_breaker.protect(wrapped)
    return wrapped


def _apply_effect_guards(
    effect: Effect,
    retry: Optional[retry_module.RetryStrategy],
    bulkhead_max: Optional[int],
    circuit_breaker: Optional[breaker_module.CircuitBreaker],
) -> Effect:
    """Apply effect guards.

    Args:
        effect (Effect): Input effect.
        retry (Optional[retry_module.RetryStrategy]): Input retry.
        bulkhead_max (Optional[int]): Input bulkhead max.
        circuit_breaker (Optional[breaker_module.CircuitBreaker]): Input circuit breaker.

    Returns:
        Effect: Computed result.
    """
    wrapped = effect
    if retry is not None:
        wrapped = _apply_retry(wrapped, retry)
    if bulkhead_max is not None:
        wrapped = _wrap_effect_bulkhead(wrapped, bulkhead_max)
    if circuit_breaker is not None:
        wrapped = _wrap_effect_circuit(wrapped, circuit_breaker)
    return wrapped


def _apply_retry(target: Any, strategy: retry_module.RetryStrategy) -> Any:
    return retry_module.retry(
        attempts=strategy.attempts,
        wait_strategy=strategy.wait_strategy,
        wait_min=strategy.wait_min,
        wait_max=strategy.wait_max,
        wait_multiplier=strategy.wait_multiplier,
        retry_on=strategy.retry_on,
    )(target)


def _wrap_effect_bulkhead(effect: Effect, max_concurrent: int) -> Effect:
    """Wrap effect bulkhead.

    Args:
        effect (Effect): Input effect.
        max_concurrent (int): Input max concurrent.

    Returns:
        Effect: Computed result.
    """

    def run(ctx: Any):
        return effect.run(ctx)

    guarded = bulkhead_module.bulkhead(max_concurrent)(run)
    return Effect(guarded)


def _wrap_effect_circuit(effect: Effect, breaker: breaker_module.CircuitBreaker) -> Effect:
    """Wrap effect circuit.

    Args:
        effect (Effect): Input effect.
        breaker (breaker_module.CircuitBreaker): Input breaker.

    Returns:
        Effect: Computed result.
    """

    def runner(ctx: Any):
        def call():
            result = effect.run(ctx)
            if is_result_instance(result) and isinstance(result, Failure):
                error = result.error
                if isinstance(error, breaker.expected_exception):
                    raise error
            return result

        protected = breaker.protect(call)
        return protected()

    return Effect(runner)

"""Retry policy helpers.

Responsibility: Define retry wrappers and backoff policies.
Usage: Use to wrap operations with retry semantics.
Boundary: Does not implement circuit breakers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union
from typing import cast

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_compat.tenacity import AsyncRetrying
from di_effect_compat.tenacity import Retrying
from di_effect_compat.tenacity import retry_if_exception_type
from di_effect_compat.tenacity import stop_after_attempt
from di_effect_compat.tenacity import wait_exponential
from di_effect_compat.tenacity import wait_fixed
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.result_predicates import is_result_instance
from di_effect_core.runtime.effect import Effect
from di_effect_core.runtime.wrapping import wraps_async_or_sync

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'retry',
    'RetryStrategy',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class RetryStrategy:
    """Configuration for retry behavior.

    Attributes:
        attempts (int): Maximum number of attempts.
        wait_strategy (str): Wait strategy name used between attempts.
        wait_min (float): Minimum wait duration in seconds.
        wait_max (float): Maximum wait duration in seconds.
        wait_multiplier (float): Exponential wait multiplier.
        retry_on (Tuple[Type[Exception], ...]): Exception types that should be retried.
    """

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
        """Build Tenacity retry configuration kwargs.

        Returns:
            dict: Dictionary of Tenacity settings.
        """
        kwargs = {
            'stop': stop_after_attempt(self.attempts),
            'retry': retry_if_exception_type(self.retry_on),
            'reraise': True,
        }

        if self.wait_strategy == 'exponential':
            kwargs['wait'] = wait_exponential(
                multiplier=self.wait_multiplier,
                min=self.wait_min,
                max=self.wait_max,
            )
        else:
            kwargs['wait'] = wait_fixed(self.wait_min)

        return kwargs


def retry(
    attempts: int = 3,
    wait_strategy: str = 'exponential',
    wait_min: float = 1.0,
    wait_max: float = 10.0,
    wait_multiplier: float = 1.0,
    retry_on: Optional[Tuple[Type[Exception], ...]] = None,
) -> Callable:
    """Build a retry decorator for callables or core Effect values.

    Args:
        attempts (int): Maximum number of attempts.
        wait_strategy (str): Wait strategy name used between attempts.
        wait_min (float): Minimum wait duration in seconds.
        wait_max (float): Maximum wait duration in seconds.
        wait_multiplier (float): Exponential wait multiplier.
        retry_on (Optional[Tuple[Type[Exception], ...]]): Exception types that should be retried.

    Returns:
        Callable: Decorator that applies retry semantics.
    """
    retry_on_types = (Exception,) if retry_on is None else retry_on
    strategy = RetryStrategy(
        attempts=attempts,
        wait_strategy=wait_strategy,
        wait_min=wait_min,
        wait_max=wait_max,
        wait_multiplier=wait_multiplier,
        retry_on=retry_on_types,
    )

    def decorator(func: Union[Callable[..., Any], Effect]) -> Union[Callable[..., Any], Effect]:
        if isinstance(func, Effect):
            return _wrap_effect(func, strategy)
        callable_func = _require_retry_callable(func)

        tenacity_kwargs = strategy.to_tenacity_kwargs()

        async def async_handler(*args: Any, **kwargs: Any) -> Any:
            async for attempt in AsyncRetrying(**tenacity_kwargs):
                with attempt:
                    return await callable_func(*args, **kwargs)
            return None

        def sync_handler(*args: Any, **kwargs: Any) -> Any:
            for attempt in Retrying(**tenacity_kwargs):
                with attempt:
                    return callable_func(*args, **kwargs)
            return None

        return wraps_async_or_sync(
            callable_func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='perf.retry',
        )

    return decorator


# ============================================================================
# Private Helpers
# ============================================================================


def _require_retry_callable(func: object) -> Callable[..., Any]:
    """Return a callable retry target after excluding ``Effect`` values.

    Args:
        func (object): Retry target candidate.

    Returns:
        Callable[..., Any]: Callable retry target.

    Raises:
        TypeError: Raised when ``func`` is an ``Effect`` instance.
    """
    if isinstance(func, Effect):
        raise TypeError('retry decorator expected a callable target')
    if not callable(func):
        raise TypeError('retry decorator expected a callable target')
    return cast(Callable[..., Any], func)


def _wrap_effect(effect: Effect, strategy: RetryStrategy) -> Effect:
    """Wrap an Effect with retry handling.

    Args:
        effect (Effect): Effect instance to wrap.
        strategy (RetryStrategy): Retry strategy configuration.

    Returns:
        Effect: Effect that retries matching failures.
    """

    def runner(ctx):
        tenacity_kwargs = strategy.to_tenacity_kwargs()
        for attempt in Retrying(**tenacity_kwargs):
            with attempt:
                result = effect.run(ctx)
                if (
                    is_result_instance(result)
                    and isinstance(result, Failure)
                    and isinstance(result.error, Exception)
                    and isinstance(result.error, strategy.retry_on)
                ):
                    raise cast(Exception, result.error)
                return result
        raise RuntimeError('Retrying yielded no attempts')  # pragma: no cover

    return Effect(runner)

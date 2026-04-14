"""Observability decorators.

Responsibility: Wrap callables with observability hooks.
Usage: Use to instrument code paths for metrics or logging.
Boundary: Does not configure telemetry backends.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Any
from typing import Callable
from typing import List
from typing import Optional

from di_effect_core.runtime.wrapping import wraps
from di_effect_core.runtime.wrapping import wraps_async_or_sync
from di_effect_adapters.observability.metrics import get_metrics_collector

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'timed',
]

# ============================================================================
# Public API
# ============================================================================


def timed(
    metric_name: str,
    *,
    collector: Optional[Any] = None,
    logger: Optional[Any] = None,
    level: str = 'info',
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Measure execution duration and emit metrics/logs.

    Args:
        metric_name (str): Metric name recorded for execution duration.
        collector (Optional[Any]): Optional metrics collector override.
        logger (Optional[Any]): Optional logger used for duration emission.
        level (str): Logger method used for duration emission.

    Returns:
        Callable[[Callable[..., Any]], Callable[..., Any]]: Decorator that wraps timed callables.
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        metrics = collector or get_metrics_collector()
        sync_wrapper_box: List[Optional[Callable[..., Any]]] = [None]
        async_wrapper_box: List[Optional[Callable[..., Any]]] = [None]

        def _get_sync_wrapper() -> Callable[..., Any]:
            wrapper = sync_wrapper_box[0]
            if wrapper is None:
                wrapper = _wrap_sync(
                    func,
                    metric_name=metric_name,
                    metrics=metrics,
                    logger=logger,
                    level=level,
                )
                sync_wrapper_box[0] = wrapper
            return wrapper

        def _get_async_wrapper() -> Callable[..., Any]:
            wrapper = async_wrapper_box[0]
            if wrapper is None:
                wrapper = _wrap_async(
                    func,
                    metric_name=metric_name,
                    metrics=metrics,
                    logger=logger,
                    level=level,
                )
                async_wrapper_box[0] = wrapper
            return wrapper

        async def async_handler(*args: Any, **kwargs: Any) -> Any:
            return await _get_async_wrapper()(*args, **kwargs)

        def sync_handler(*args: Any, **kwargs: Any) -> Any:
            return _get_sync_wrapper()(*args, **kwargs)

        return wraps_async_or_sync(
            func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='observability.timed',
        )

    return decorator


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_metrics(
    metrics: Any,
    logger: Optional[Any],
    level: str,
    metric_name: str,
    duration_ms: float,
) -> None:
    """Emit metrics.

    Args:
        metrics (Any): Metrics collector receiving duration values.
        logger (Optional[Any]): Optional logger receiving duration events.
        level (str): Logger method used for emission.
        metric_name (str): Metric name associated with the duration.
        duration_ms (float): Measured duration in milliseconds.
    """
    metrics.record_duration(metric_name, duration_ms)
    if logger is not None:
        log_method = getattr(logger, level, logger.info)
        log_method(metric_name, duration_ms=duration_ms)


def _wrap_sync(
    func: Callable[..., Any],
    *,
    metric_name: str,
    metrics: Any,
    logger: Optional[Any],
    level: str,
) -> Callable[..., Any]:
    """Wrap a synchronous callable with timing instrumentation.

    Args:
        func (Callable[..., Any]): Callable to instrument.
        metric_name (str): Metric name recorded for execution duration.
        metrics (Any): Metrics collector receiving duration values.
        logger (Optional[Any]): Optional logger receiving duration events.
        level (str): Logger method used for emission.

    Returns:
        Callable[..., Any]: Wrapped synchronous callable.
    """

    @wraps(func, feature='observability.timed')
    def _wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            duration_ms = (time.perf_counter() - start) * 1000.0
            _emit_metrics(metrics, logger, level, metric_name, duration_ms)

    return _wrapper


def _wrap_async(
    func: Callable[..., Any],
    *,
    metric_name: str,
    metrics: Any,
    logger: Optional[Any],
    level: str,
) -> Callable[..., Any]:
    """Wrap an asynchronous callable with timing instrumentation.

    Args:
        func (Callable[..., Any]): Callable to instrument.
        metric_name (str): Metric name recorded for execution duration.
        metrics (Any): Metrics collector receiving duration values.
        logger (Optional[Any]): Optional logger receiving duration events.
        level (str): Logger method used for emission.

    Returns:
        Callable[..., Any]: Wrapped asynchronous callable.
    """

    @wraps(func, feature='observability.timed')
    async def _wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return await func(*args, **kwargs)
        finally:
            duration_ms = (time.perf_counter() - start) * 1000.0
            _emit_metrics(metrics, logger, level, metric_name, duration_ms)

    return _wrapper

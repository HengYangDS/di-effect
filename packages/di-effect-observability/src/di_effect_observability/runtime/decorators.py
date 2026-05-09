"""Observability decorators.

Responsibility: Wrap callables with observability hooks.
Usage: Use to instrument code paths for metrics or logging.
Boundary: Does not configure telemetry backends.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Awaitable
from typing import Callable
from typing import List
from typing import Optional
from typing import cast

from typing_extensions import Protocol

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.runtime.wrapping import wraps
from di_effect_core.runtime.wrapping import wraps_async_or_sync
from di_effect_observability.plugins.metrics import get_metrics_collector

# ============================================================================
# Definition Support
# ============================================================================


class _MetricsRecorder(Protocol):
    """Metric recorder surface used by observability decorators."""

    def record_duration(self, metric_name: str, duration_ms: float) -> None:
        """Record one duration value."""
        ...


# ============================================================================
# Public API
# ============================================================================


def timed(
    metric_name: str,
    *,
    collector: Optional[_MetricsRecorder] = None,
    logger: Optional[DynamicValue] = None,
    level: str = 'info',
) -> Callable[[Callable[..., object]], Callable[..., object]]:
    """Measure execution duration and emit metrics/logs."""

    def decorator(func: Callable[..., object]) -> Callable[..., object]:
        metrics = collector or get_metrics_collector()
        sync_wrapper_box: List[Optional[Callable[..., object]]] = [None]
        async_wrapper_box: List[Optional[Callable[..., Awaitable[object]]]] = [None]

        def _get_sync_wrapper() -> Callable[..., object]:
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

        def _get_async_wrapper() -> Callable[..., Awaitable[object]]:
            wrapper = async_wrapper_box[0]
            if wrapper is None:
                wrapper = _wrap_async(
                    cast(Callable[..., Awaitable[object]], func),
                    metric_name=metric_name,
                    metrics=metrics,
                    logger=logger,
                    level=level,
                )
                async_wrapper_box[0] = wrapper
            return wrapper

        async def async_handler(*args: object, **kwargs: object) -> object:
            return await _get_async_wrapper()(*args, **kwargs)

        def sync_handler(*args: object, **kwargs: object) -> object:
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
    metrics: _MetricsRecorder,
    logger: Optional[DynamicValue],
    level: str,
    metric_name: str,
    duration_ms: float,
) -> None:
    """Emit metrics."""
    metrics.record_duration(metric_name, duration_ms)
    if logger is not None:
        log_method = getattr(logger, level, logger.info)
        log_method(metric_name, duration_ms=duration_ms)


def _wrap_sync(
    func: Callable[..., object],
    *,
    metric_name: str,
    metrics: _MetricsRecorder,
    logger: Optional[DynamicValue],
    level: str,
) -> Callable[..., object]:
    """Wrap a synchronous callable with timing instrumentation."""

    @wraps(func, feature='observability.timed')
    def _wrapper(*args: object, **kwargs: object) -> object:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            duration_ms = (time.perf_counter() - start) * 1000.0
            _emit_metrics(metrics, logger, level, metric_name, duration_ms)

    return _wrapper


def _wrap_async(
    func: Callable[..., Awaitable[object]],
    *,
    metric_name: str,
    metrics: _MetricsRecorder,
    logger: Optional[DynamicValue],
    level: str,
) -> Callable[..., Awaitable[object]]:
    """Wrap an asynchronous callable with timing instrumentation."""

    @wraps(func, feature='observability.timed')
    async def _wrapper(*args: object, **kwargs: object) -> object:
        start = time.perf_counter()
        try:
            return await func(*args, **kwargs)
        finally:
            duration_ms = (time.perf_counter() - start) * 1000.0
            _emit_metrics(metrics, logger, level, metric_name, duration_ms)

    return cast(Callable[..., Awaitable[object]], _wrapper)

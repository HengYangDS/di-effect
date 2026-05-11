"""Reactive stream helpers.

Responsibility: Provide stream composition and backpressure utilities.
Usage: Use to build reactive pipelines.
Boundary: No transport or broker integration.
"""

# ============================================================================
# Imports
# ============================================================================

from enum import Enum
from typing import Callable
from typing import Deque
from typing import Iterable
from typing import Optional

from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_callable
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_orchestration.runtime.integrations.dependencies import (
    integration_optional_dependency,
)
from di_effect_orchestration.runtime.integrations.registry import INTEGRATION_RX

# ============================================================================
# Types and Constants
# ============================================================================

_RX = integration_optional_dependency(INTEGRATION_RX)

# ============================================================================
# Public API
# ============================================================================


class BackpressureStrategy(str, Enum):
    """Backpressure strategies for bounded buffers."""

    BUFFER = 'buffer'
    DROP_OLDEST = 'drop_oldest'
    DROP_LATEST = 'drop_latest'
    ERROR = 'error'


def apply_backpressure(
    buffer: Deque[object],
    item: object,
    *,
    max_size: Optional[int],
    strategy: BackpressureStrategy = BackpressureStrategy.DROP_OLDEST,
) -> bool:
    """Apply a backpressure strategy to a deque buffer."""
    if max_size is not None and max_size <= 0:
        raise ValueError('max_size must be positive or None')
    if max_size is None or len(buffer) < max_size:
        buffer.append(item)
        return True
    if strategy == BackpressureStrategy.BUFFER:
        buffer.append(item)
        return True
    if strategy == BackpressureStrategy.DROP_OLDEST:
        buffer.popleft()
        buffer.append(item)
        return True
    if strategy == BackpressureStrategy.DROP_LATEST:
        return False
    if strategy == BackpressureStrategy.ERROR:
        raise OverflowError('buffer overflow')
    raise ValueError('unsupported backpressure strategy')


class SimpleObservable:
    """Minimal observable implementation for fallback usage."""

    def __init__(self, iterable: Iterable[object]) -> None:
        """Initialize with an iterable data source."""
        self._iterable = iterable

    def subscribe(
        self,
        on_next: Callable[[object], None],
        on_error: Optional[Callable[[Exception], None]] = None,
        on_completed: Optional[Callable[[], None]] = None,
    ) -> None:
        """Subscribe callbacks to the iterable stream."""
        try:
            for item in self._iterable:
                on_next(item)
        except DEFAULT_SAFE_EXCEPTIONS as exc:
            if on_error is None:
                raise
            on_error(exc)
            return
        if on_completed is not None:
            on_completed()


def to_observable(iterable: Iterable[object], *, rx_module: Optional[object] = None) -> object:
    """Create an observable from an iterable."""
    module = rx_module
    if module is None and optional_available(_RX):
        module = _RX.require('rx')
    if module is not None:
        factory = getattr(module, 'from_iterable', None)
        factory = require_callable(factory, message='rx.from_iterable not found')
        return factory(iterable)
    return SimpleObservable(iterable)


def collect_observable(observable: object) -> list:
    """Collect items from an observable into a list."""
    items = []

    def _on_next(value: object) -> None:
        items.append(value)

    def _on_error(error: Exception) -> None:
        raise error

    def _on_completed() -> None:
        return None

    subscribe = getattr(observable, 'subscribe', None)
    subscribe = require_callable(subscribe, message='observable subscribe method not callable')
    subscribe(_on_next, _on_error, _on_completed)
    return items

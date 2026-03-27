"""Reactive stream helpers.

Responsibility: Provide stream composition and backpressure utilities.
Usage: Use to build reactive pipelines.
Boundary: No transport or broker integration.
"""

# ============================================================================
# Imports
# ============================================================================

from enum import Enum
from typing import Any
from typing import Callable
from typing import Deque
from typing import Iterable
from typing import Optional

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_callable
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS

# ============================================================================
# Dependency Guard
# ============================================================================

_RX = optional('rx', import_path='rx')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BackpressureStrategy',
    'apply_backpressure',
    'SimpleObservable',
    'to_observable',
    'collect_observable',
]

# ============================================================================
# Public API
# ============================================================================


class BackpressureStrategy(str, Enum):
    """Backpressure strategies for bounded buffers.

    Attributes:
        BUFFER (str): Stored BUFFER.
        DROP_OLDEST (str): Stored DROP OLDEST.
        DROP_LATEST (str): Stored DROP LATEST.
        ERROR (str): Stored ERROR.
    """

    BUFFER: str = 'buffer'
    DROP_OLDEST: str = 'drop_oldest'
    DROP_LATEST: str = 'drop_latest'
    ERROR: str = 'error'


def apply_backpressure(
    buffer: Deque[Any],
    item: Any,
    *,
    max_size: Optional[int],
    strategy: BackpressureStrategy = BackpressureStrategy.DROP_OLDEST,
) -> bool:
    """Apply a backpressure strategy to a deque buffer.

    Args:
        buffer (Deque[Any]): Input buffer.
        item (Any): Input item.
        max_size (Optional[int]): Input max size.
        strategy (BackpressureStrategy): Input strategy.

    Returns:
        bool: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
        OverflowError: Raised when the operation fails.
    """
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

    def __init__(self, iterable: Iterable[Any]) -> None:
        """Initialize with an iterable data source.

        Args:
            iterable (Iterable[Any]): Input iterable.
        """
        self._iterable = iterable

    def subscribe(
        self,
        on_next: Callable[[Any], None],
        on_error: Optional[Callable[[Exception], None]] = None,
        on_completed: Optional[Callable[[], None]] = None,
    ) -> None:
        """Subscribe callbacks to the iterable stream.

        Args:
            on_next (Callable[[Any], None]): Input on next.
            on_error (Optional[Callable[[Exception], None]]): Input on error.
            on_completed (Optional[Callable[[], None]]): Input on completed.

        Raises:
            DEFAULT_SAFE_EXCEPTIONS: Raised when the operation fails.
        """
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


def to_observable(iterable: Iterable[Any], *, rx_module: Optional[object] = None) -> Any:
    """Create an observable from an iterable.

    Args:
        iterable (Iterable[Any]): Input iterable.
        rx_module (Optional[object]): Input rx module.

    Returns:
        Any: Computed result.
    """
    module = rx_module
    if module is None and optional_available(_RX):
        module = _RX.require('rx')
    if module is not None:
        factory = getattr(module, 'from_iterable', None)
        factory = require_callable(factory, message='rx.from_iterable not found')
        return factory(iterable)
    return SimpleObservable(iterable)


def collect_observable(observable: Any) -> list:
    """Collect items from an observable into a list.

    Args:
        observable (Any): Input observable.

    Returns:
        list: Computed result.
    """
    items = []

    def _on_next(value: Any) -> None:
        items.append(value)

    def _on_error(error: Exception) -> None:
        raise error

    def _on_completed() -> None:
        return None

    subscribe = getattr(observable, 'subscribe', None)
    subscribe = require_callable(subscribe, message='observable subscribe method not callable')
    subscribe(_on_next, _on_error, _on_completed)
    return items

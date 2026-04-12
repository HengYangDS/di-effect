"""Provider-neutral resource pool helpers for adapter integrations.

Responsibility: Provide reusable pooling primitives for provider adapters.
Usage: Use when an adapter lacks a native pool or needs lifecycle refresh.
Boundary: No provider-specific connection, session, or scope semantics.
"""

# ============================================================================
# Imports
# ============================================================================

import queue
import threading
import time
from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Optional
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ResourcePool',
    'normalize_keepalive',
    'normalize_pool_size',
]

# ============================================================================
# Public API
# ============================================================================


class ResourcePool:
    """Generic resource pool with optional keepalive refresh."""

    def __init__(
        self,
        factory: Callable[[], Any],
        *,
        max_size: int = 5,
        keepalive_s: Optional[float] = None,
        close: Optional[Callable[[Any], Any]] = None,
    ) -> None:
        """Initialize a resource pool.

        Args:
            factory (Callable[[], Any]): Callable that creates a new resource.
            max_size (int): Maximum pool size.
            keepalive_s (Optional[float]): Optional keepalive interval in seconds.
            close (Optional[Callable[[Any], Any]]): Optional close callable for resources.
        """
        self._factory = factory
        self._max_size = normalize_pool_size(max_size, field='max_size')
        self._keepalive_s = normalize_keepalive(keepalive_s, field='keepalive_s')
        self._close = close
        self._queue: 'queue.LifoQueue[Tuple[Any, float]]' = queue.LifoQueue(maxsize=self._max_size)
        self._lock = threading.Lock()
        self._created = 0
        self._closed = False

    @property
    def max_size(self) -> int:
        """Return the maximum pool size.

        Returns:
            int: Computed result.
        """
        return self._max_size

    @property
    def keepalive_s(self) -> float:
        """Return the keepalive interval in seconds.

        Returns:
            float: Computed result.
        """
        return self._keepalive_s

    def _should_refresh(self, last_used: float) -> bool:
        """Return whether refresh.

        Args:
            last_used (float): Input last used.

        Returns:
            bool: Computed result.
        """
        if self._keepalive_s <= 0:
            return False
        return (_now() - last_used) > self._keepalive_s

    def acquire(self, *, timeout: Optional[float] = None) -> Any:
        """Acquire a resource from the pool.

        Args:
            timeout (Optional[float]): Optional timeout in seconds.

        Returns:
            Any: Resource instance.

        Raises:
            RuntimeError: When the pool is closed.
            TimeoutError: When acquisition times out.
        """
        if self._closed:
            raise RuntimeError('ResourcePool is closed')
        try:
            resource, last_used = self._queue.get_nowait()
            if self._should_refresh(last_used):
                _close_resource(resource, self._close)
                return self._factory()
            return resource
        except queue.Empty:
            pass

        with self._lock:
            if self._closed:
                raise RuntimeError('ResourcePool is closed')
            if self._created < self._max_size:
                self._created += 1
                return self._factory()

        try:
            resource, last_used = self._queue.get(timeout=timeout)
        except queue.Empty as exc:
            raise TimeoutError('ResourcePool acquire timeout') from exc

        if self._should_refresh(last_used):
            _close_resource(resource, self._close)
            return self._factory()
        return resource

    def release(self, resource: Any) -> None:
        """Release a resource back to the pool.

        Args:
            resource (Any): Resource instance to release.
        """
        if resource is None:
            return
        if self._closed:
            _close_resource(resource, self._close)
            return
        try:
            self._queue.put_nowait((resource, _now()))
        except queue.Full:
            _close_resource(resource, self._close)
            with self._lock:
                self._created = max(0, self._created - 1)

    def close(self) -> None:
        """Close the pool and release all resources."""
        with self._lock:
            self._closed = True
        while True:
            try:
                resource, _last_used = self._queue.get_nowait()
            except queue.Empty:
                break
            _close_resource(resource, self._close)
        with self._lock:
            self._created = 0

    @contextmanager
    def resource_scope(self, *, timeout: Optional[float] = None) -> Iterator[Any]:
        """Yield a resource from the pool.

        Args:
            timeout (Optional[float]): Optional timeout in seconds.

        Yields:
            Any: Resource instance.
        """
        resource = self.acquire(timeout=timeout)
        try:
            yield resource
        finally:
            self.release(resource)


# ============================================================================
# Private Helpers
# ============================================================================


def _now() -> float:
    return time.time()


def normalize_pool_size(value: int, *, field: str) -> int:
    """Normalize pool size.

    Args:
        value (int): Input value.
        field (str): Input field.

    Returns:
        int: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f'{field} must be a positive integer')
    return value


def normalize_keepalive(value: Optional[float], *, field: str) -> float:
    """Normalize keepalive.

    Args:
        value (Optional[float]): Input value.
        field (str): Input field.

    Returns:
        float: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if value is None:
        return 0.0
    if not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f'{field} must be a non-negative number')
    return float(value)


def _close_resource(resource: Any, close: Optional[Callable[[Any], Any]]) -> None:
    """Close resource.

    Args:
        resource (Any): Input resource.
        close (Optional[Callable[[Any], Any]]): Input close.
    """
    if close is not None:
        close(resource)
        return
    closer = getattr(resource, 'close', None)
    if callable(closer):
        closer()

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
from typing import Callable
from typing import Iterator
from typing import Optional
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def normalize_pool_size(value: int, *, field: str) -> int:
    """Normalize pool size."""
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f'{field} must be a positive integer')
    return value


def normalize_keepalive(value: Optional[float], *, field: str) -> float:
    """Normalize keepalive."""
    if value is None:
        return 0.0
    if not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f'{field} must be a non-negative number')
    return float(value)


class ResourcePool:
    """Generic resource pool with optional keepalive refresh."""

    def __init__(
        self,
        factory: Callable[[], object],
        *,
        max_size: int = 5,
        keepalive_s: Optional[float] = None,
        close: Optional[Callable[[object], object]] = None,
    ) -> None:
        """Initialize a resource pool."""
        self._factory = factory
        self._max_size = normalize_pool_size(max_size, field='max_size')
        self._keepalive_s = normalize_keepalive(keepalive_s, field='keepalive_s')
        self._close = close
        self._queue: queue.LifoQueue[Tuple[object, float]] = queue.LifoQueue(maxsize=self._max_size)
        self._lock = threading.Lock()
        self._created = 0
        self._closed = False

    @property
    def max_size(self) -> int:
        """Return the maximum pool size."""
        return self._max_size

    @property
    def keepalive_s(self) -> float:
        """Return the keepalive interval in seconds."""
        return self._keepalive_s

    def acquire(self, *, timeout: Optional[float] = None) -> object:
        """Acquire a resource from the pool."""
        if self._closed:
            raise RuntimeError('ResourcePool is closed')
        try:
            resource, last_used = self._queue.get_nowait()
        except queue.Empty:
            with self._lock:
                if self._closed:
                    raise RuntimeError('ResourcePool is closed') from None
                if self._created < self._max_size:
                    self._created += 1
                    return self._factory()

            try:
                resource, last_used = self._queue.get(timeout=timeout)
            except queue.Empty as exc:
                raise TimeoutError('ResourcePool acquire timeout') from exc
        else:
            if _should_refresh_resource(
                keepalive_s=self._keepalive_s,
                last_used=last_used,
                now=time.time(),
            ):
                _close_resource(resource, self._close)
                return self._factory()
            return resource

        if _should_refresh_resource(
            keepalive_s=self._keepalive_s,
            last_used=last_used,
            now=time.time(),
        ):
            _close_resource(resource, self._close)
            return self._factory()
        return resource

    def release(self, resource: object) -> None:
        """Release a resource back to the pool."""
        if resource is None:
            return
        if self._closed:
            _close_resource(resource, self._close)
            return
        try:
            self._queue.put_nowait((resource, time.time()))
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
    def resource_scope(self, *, timeout: Optional[float] = None) -> Iterator[object]:
        """Yield a resource from the pool."""
        resource = self.acquire(timeout=timeout)
        try:
            yield resource
        finally:
            self.release(resource)


# ============================================================================
# Private Helpers
# ============================================================================


def _should_refresh_resource(
    *,
    keepalive_s: float,
    last_used: float,
    now: float,
) -> bool:
    """Return whether a pooled resource should be refreshed."""
    if keepalive_s <= 0:
        return False
    return (now - last_used) > keepalive_s


def _close_resource(resource: object, close: Optional[Callable[[object], object]]) -> None:
    """Close a resource using the configured strategy when possible."""
    if close is not None:
        close(resource)
        return
    closer = getattr(resource, 'close', None)
    if callable(closer):
        closer()

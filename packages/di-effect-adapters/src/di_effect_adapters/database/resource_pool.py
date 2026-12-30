"""Provider-neutral resource pool helpers for adapter integrations.

Responsibility: Provide reusable pooling primitives for provider adapters.
Usage: Use when an adapter lacks a native pool or needs lifecycle refresh.
Boundary: No provider-specific connection, session, or scope semantics.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
import time
from collections.abc import Callable
from collections.abc import Generator
from contextlib import contextmanager

# ============================================================================
# Public API
# ============================================================================


def normalize_pool_size(value: int, *, field: str) -> int:
    """Normalize pool size."""
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field} must be a positive integer")
    return value


def normalize_keepalive(value: float | None, *, field: str) -> float:
    """Normalize keepalive."""
    if value is None:
        return 0.0
    if not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"{field} must be a non-negative number")
    return float(value)


class ResourcePool:
    """Generic resource pool with optional keepalive refresh."""

    def __init__(
        self,
        factory: Callable[[], object],
        *,
        max_size: int = 5,
        keepalive_s: float | None = None,
        close: Callable[[object], object] | None = None,
    ) -> None:
        """Initialize a resource pool."""
        self._factory = factory
        self._max_size = normalize_pool_size(max_size, field="max_size")
        self._keepalive_s = normalize_keepalive(keepalive_s, field="keepalive_s")
        self._close = close
        self._condition = threading.Condition()
        self._idle: list[tuple[object, float]] = []
        self._in_use = 0
        self._closed = False

    @property
    def max_size(self) -> int:
        """Return the maximum pool size."""
        return self._max_size

    @property
    def keepalive_s(self) -> float:
        """Return the keepalive interval in seconds."""
        return self._keepalive_s

    def acquire(self, *, timeout: float | None = None) -> object:
        """Acquire a resource from the pool."""
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            with self._condition:
                resource, stale = self._reserve_locked(deadline)
            if stale:
                _close_resource(resource, self._close)
                continue
            if resource is not None:
                return resource
            try:
                return self._factory()
            except BaseException:
                with self._condition:
                    self._in_use = max(0, self._in_use - 1)
                    self._condition.notify()
                raise

    def _reserve_locked(self, deadline: float | None) -> tuple[object, bool]:
        """Return an idle resource, a stale resource to close, or no resource to create one."""
        while True:
            if self._closed:
                raise RuntimeError("ResourcePool is closed")
            if self._idle:
                resource, last_used = self._idle.pop()
                if _should_refresh_resource(
                    keepalive_s=self._keepalive_s,
                    last_used=last_used,
                    now=time.monotonic(),
                ):
                    return resource, True
                self._in_use += 1
                return resource, False
            if self._in_use < self._max_size:
                self._in_use += 1
                return None, False
            if deadline is None:
                self._condition.wait()
                continue
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("ResourcePool acquire timeout")
            self._condition.wait(remaining)

    def release(self, resource: object) -> None:
        """Release a resource back to the pool."""
        if resource is None:
            return
        close_now = False
        with self._condition:
            if self._closed:
                close_now = True
            else:
                self._in_use = max(0, self._in_use - 1)
                if len(self._idle) >= self._max_size:
                    close_now = True
                else:
                    self._idle.append((resource, time.monotonic()))
                    self._condition.notify()
        if close_now:
            _close_resource(resource, self._close)

    def discard(self, resource: object) -> None:
        """Close a resource instead of returning it to the pool."""
        if resource is None:
            return
        with self._condition:
            self._in_use = max(0, self._in_use - 1)
            self._condition.notify()
        _close_resource(resource, self._close)

    def close(self) -> None:
        """Close the pool and release all resources."""
        with self._condition:
            self._closed = True
            idle = list(self._idle)
            self._idle.clear()
            self._in_use = 0
            self._condition.notify_all()
        for resource, _last_used in idle:
            _close_resource(resource, self._close)

    @contextmanager
    def resource_scope(self, *, timeout: float | None = None) -> Generator[object]:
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


def _close_resource(resource: object, close: Callable[[object], object] | None) -> None:
    """Close a resource using the configured strategy when possible."""
    if close is not None:
        close(resource)
        return
    closer = getattr(resource, "close", None)
    if callable(closer):
        closer()

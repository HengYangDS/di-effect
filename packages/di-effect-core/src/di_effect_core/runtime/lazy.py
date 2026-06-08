"""Lazy dependency wrapper for deferred resolution.

Responsibility: Represent lazily-resolved dependencies so resolution stays consistent.
Usage: Use to defer dependency resolution until access.
Boundary: No injector creation or configuration.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import asyncio
import inspect
import threading
from typing import TYPE_CHECKING
from typing import cast

from lazy_object_proxy import Proxy

from di_effect_core.concurrency.asyncio import get_event_loop_safe
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.normalize import ensure_dep_key

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Coroutine

    from di_effect_core.keys.core import DepKey

# ============================================================================
# Types and Constants
# ============================================================================

_LAZY_UNRESOLVED = object()

# ============================================================================
# Definition Bindings
# ============================================================================

_PendingResolution = tuple[asyncio.Future | None, object]

# ============================================================================
# Public API
# ============================================================================


class Lazy[T]:
    """Deferred dependency proxy."""

    def __init__(
        self,
        dep_key: DepKey,
        resolver: Callable[[], object],
        *,
        is_async: bool = False,
    ) -> None:
        """Initialize a lazy dependency proxy."""
        self._dep_key = ensure_dep_key(dep_key)
        self._resolver = resolver
        self._instance: object = _LAZY_UNRESOLVED
        self._proxy: Proxy | None = None
        self._is_async = is_async
        self._pending: asyncio.Future | None = None
        self._async_lock: asyncio.Lock | None = None
        self._lock = threading.Lock()

    def get(self) -> T:
        """Resolve and return the value synchronously.

        Thread-safe: uses a lock to prevent duplicate resolution.
        None is a valid resolved value.

        """
        if self._is_async:
            raise ContractError('Async Lazy requires await lazy.aget()')
        if self._instance is not _LAZY_UNRESOLVED:
            return cast('T', self._instance)
        with self._lock:
            if self._instance is not _LAZY_UNRESOLVED:
                return cast('T', self._instance)
            self._instance = self._resolver()
        return cast('T', self._instance)

    async def aget(self) -> T:
        """Resolve and return the value asynchronously.

        Thread-model: assumes a single-threaded event loop (standard asyncio).
        Uses ``asyncio.Lock`` to serialise concurrent coroutine access within
        the same event loop, preventing duplicate resolution.

        """
        if self._instance is not _LAZY_UNRESOLVED:
            return cast('T', self._instance)

        pending, value = await self._resolve_or_wait()
        if value is not _LAZY_UNRESOLVED:
            return cast('T', value)

        if pending is None:
            raise ContractError('Lazy pending task missing')

        result = await self._await_pending(pending)
        await self._finalize_pending(pending, result)
        return result

    async def _resolve_or_wait(self) -> _PendingResolution:
        async with self._ensure_async_lock():
            if self._instance is not _LAZY_UNRESOLVED:
                return None, self._instance
            pending, value = self._start_pending_locked()
            if value is not _LAZY_UNRESOLVED:
                return None, value
            return pending, _LAZY_UNRESOLVED

    def _ensure_async_lock(self) -> asyncio.Lock:
        if self._async_lock is None:
            self._async_lock = asyncio.Lock()
        return self._async_lock

    def _start_pending_locked(self) -> _PendingResolution:
        if self._pending is not None:
            return self._pending, _LAZY_UNRESOLVED
        value = self._resolver()
        if inspect.isawaitable(value):
            loop = get_event_loop_safe()
            pending = loop.create_task(cast('Coroutine[object, object, T]', value))
            self._pending = pending
            return pending, _LAZY_UNRESOLVED
        self._instance = value
        return None, value

    async def _await_pending(self, pending: asyncio.Future) -> T:
        try:
            # Shield shared resolution from per-await cancellation.
            return await asyncio.shield(pending)
        except BaseException:
            await self._reset_pending_after_failure(pending)
            raise

    async def _reset_pending_after_failure(self, pending: asyncio.Future) -> None:
        if not pending.done():
            return
        # Reset pending on failure/cancellation to allow retries.
        if pending.cancelled():
            await self._clear_pending_if_matches(pending)
            return
        exc = pending.exception()
        if exc is not None:
            await self._clear_pending_if_matches(pending)

    async def _clear_pending_if_matches(self, pending: asyncio.Future) -> None:
        async with self._ensure_async_lock():
            if self._pending is pending:
                self._pending = None

    async def _finalize_pending(self, pending: asyncio.Future, result: T) -> None:
        async with self._ensure_async_lock():
            if self._instance is _LAZY_UNRESOLVED:
                self._instance = result
            if self._pending is pending:
                self._pending = None

    def __await__(self) -> object:
        """Await the lazy value using async resolution."""
        return self.aget().__await__()

    def __getattr__(self, name: str) -> object:
        """Delegate attribute access to the resolved instance."""
        if self._is_async:
            if self._instance is _LAZY_UNRESOLVED:
                raise ContractError('Async Lazy not resolved. Await lazy.aget() first.')
            return getattr(self._instance, name)
        if self._proxy is None:
            self._proxy = Proxy(self.get)
        return getattr(self._proxy, name)

    def __call__(self, *args: object, **kwargs: object) -> object:
        """Call the resolved instance."""
        target = cast('Callable[..., object]', self.get())
        return target(*args, **kwargs)

    def __repr__(self) -> str:
        """Return a debug representation of the lazy wrapper."""
        label = key_display(self._dep_key)
        if self._instance is _LAZY_UNRESOLVED:
            return f'Lazy[{label}](unresolved)'
        return f'Lazy[{label}]({self._instance!r})'


def make_lazy(dep_key: DepKey, resolver: Callable[[], object], *, is_async: bool = False) -> Lazy:
    """Construct a Lazy wrapper for a dependency."""
    return Lazy(dep_key, resolver, is_async=is_async)


def lazy_target(dep_type: object) -> object | None:
    """Return the underlying target type for Lazy annotations."""
    if dep_type is Lazy:
        return None
    origin = getattr(dep_type, '__origin__', None)
    if origin is Lazy:
        args = getattr(dep_type, '__args__', ())
        if args:
            return args[0]
    return None

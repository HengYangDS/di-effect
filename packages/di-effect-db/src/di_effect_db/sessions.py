"""Session scope helpers for database integrations.

Responsibility: Adapt session scope helpers for database integrations.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
import queue
import threading
import time
from contextlib import contextmanager
from typing import Any
from typing import Awaitable
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.contextlib import asynccontextmanager
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.scope.builder import context_builder

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_CONNECTION_KEY',
    'DEFAULT_SESSION_KEY',
    'ResourcePool',
    'async_connection_scope',
    'async_session_scope',
    'async_transaction_scope',
    'connection_scope',
    'get_connection',
    'get_session',
    'session_scope',
    'transaction_scope',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SESSION_KEY = 'db.session'
DEFAULT_CONNECTION_KEY = 'db.connection'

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
        self._factory = factory
        self._max_size = _normalize_pool_size(max_size, field='max_size')
        self._keepalive_s = _normalize_keepalive(keepalive_s, field='keepalive_s')
        self._close = close
        self._queue: 'queue.LifoQueue[Tuple[Any, float]]' = queue.LifoQueue(maxsize=self._max_size)
        self._lock = threading.Lock()
        self._created = 0
        self._closed = False

    @property
    def max_size(self) -> int:
        return self._max_size

    @property
    def keepalive_s(self) -> float:
        return self._keepalive_s

    def _should_refresh(self, last_used: float) -> bool:
        if self._keepalive_s <= 0:
            return False
        return (_now() - last_used) > self._keepalive_s

    def acquire(self, *, timeout: Optional[float] = None) -> Any:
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
        resource = self.acquire(timeout=timeout)
        try:
            yield resource
        finally:
            self.release(resource)


@contextmanager
def session_scope(
    factory: Callable[[], Any],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    close: Optional[Callable[[Any], Any]] = None,
) -> Iterator[Any]:
    """Bind a session to the request scope."""
    session = factory()
    builder = context_builder(key, bindings)
    with builder.scope(session):
        try:
            yield session
        finally:
            _close_session(session, close)


@contextmanager
def transaction_scope(
    factory: Callable[[], Any],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    close: Optional[Callable[[Any], Any]] = None,
    commit: Optional[Callable[[Any], Any]] = None,
    rollback: Optional[Callable[[Any], Any]] = None,
) -> Iterator[Any]:
    """Bind a session and manage transaction commit/rollback."""
    session = factory()
    builder = context_builder(key, bindings)
    with builder.scope(session):
        try:
            yield session
        except DEFAULT_SAFE_EXCEPTIONS:
            _rollback_session(session, rollback)
            raise
        else:
            _commit_session(session, commit)
        finally:
            _close_session(session, close)


@contextmanager
def connection_scope(
    pool: Any,
    *,
    key: str = DEFAULT_CONNECTION_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    acquire: Optional[Callable[[Any], Any]] = None,
    release: Optional[Callable[[Any, Any], Any]] = None,
) -> Iterator[Any]:
    """Bind a connection from a pool to the request scope."""
    connection = _acquire_connection(pool, acquire)
    builder = context_builder(key, bindings)
    with builder.scope(connection):
        try:
            yield connection
        finally:
            _release_connection(pool, connection, release)


@asynccontextmanager
async def async_session_scope(
    factory: Callable[[], Awaitable[Any]],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    close: Optional[Callable[[Any], Any]] = None,
):
    """Bind an async session to the request scope."""
    session = await _maybe_await(factory())
    builder = context_builder(key, bindings)
    with builder.scope(session):
        try:
            yield session
        finally:
            await _close_session_async(session, close)


@asynccontextmanager
async def async_transaction_scope(
    factory: Callable[[], Awaitable[Any]],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    close: Optional[Callable[[Any], Any]] = None,
    commit: Optional[Callable[[Any], Any]] = None,
    rollback: Optional[Callable[[Any], Any]] = None,
):
    """Bind an async session and manage transaction commit/rollback."""
    session = await _maybe_await(factory())
    builder = context_builder(key, bindings)
    with builder.scope(session):
        try:
            yield session
        except DEFAULT_SAFE_EXCEPTIONS:
            await _rollback_session_async(session, rollback)
            raise
        else:
            await _commit_session_async(session, commit)
        finally:
            await _close_session_async(session, close)


@asynccontextmanager
async def async_connection_scope(
    pool: Any,
    *,
    key: str = DEFAULT_CONNECTION_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    acquire: Optional[Callable[[Any], Any]] = None,
    release: Optional[Callable[[Any, Any], Any]] = None,
):
    """Bind an async connection from a pool to the request scope."""
    connection = await _acquire_connection_async(pool, acquire)
    builder = context_builder(key, bindings)
    with builder.scope(connection):
        try:
            yield connection
        finally:
            await _release_connection_async(pool, connection, release)


def get_session(key: str = DEFAULT_SESSION_KEY) -> Optional[Any]:
    """Return the current session from the request scope."""
    return context_builder(key).get()


def get_connection(key: str = DEFAULT_CONNECTION_KEY) -> Optional[Any]:
    """Return the current connection from the request scope."""
    return context_builder(key).get()


# ============================================================================
# Private Helpers
# ============================================================================


def _now() -> float:
    return time.time()


def _normalize_pool_size(value: int, *, field: str) -> int:
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f'{field} must be a positive integer')
    return value


def _normalize_keepalive(value: Optional[float], *, field: str) -> float:
    if value is None:
        return 0.0
    if not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f'{field} must be a non-negative number')
    return float(value)


def _close_resource(resource: Any, close: Optional[Callable[[Any], Any]]) -> None:
    if close is not None:
        close(resource)
        return
    closer = getattr(resource, 'close', None)
    if callable(closer):
        closer()


def _close_session(session: Any, close: Optional[Callable[[Any], Any]]) -> None:
    if close is not None:
        close(session)
        return
    closer = getattr(session, 'close', None)
    if callable(closer):
        closer()


def _commit_session(session: Any, commit: Optional[Callable[[Any], Any]]) -> None:
    if commit is not None:
        commit(session)
        return
    committer = getattr(session, 'commit', None)
    if callable(committer):
        committer()


def _rollback_session(session: Any, rollback: Optional[Callable[[Any], Any]]) -> None:
    if rollback is not None:
        rollback(session)
        return
    rollbacker = getattr(session, 'rollback', None)
    if callable(rollbacker):
        rollbacker()


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


async def _close_session_async(session: Any, close: Optional[Callable[[Any], Any]]) -> None:
    if close is not None:
        await _maybe_await(close(session))
        return
    closer = getattr(session, 'close', None)
    if callable(closer):
        await _maybe_await(closer())


async def _commit_session_async(session: Any, commit: Optional[Callable[[Any], Any]]) -> None:
    if commit is not None:
        await _maybe_await(commit(session))
        return
    committer = getattr(session, 'commit', None)
    if callable(committer):
        await _maybe_await(committer())


async def _rollback_session_async(
    session: Any,
    rollback: Optional[Callable[[Any], Any]],
) -> None:
    if rollback is not None:
        await _maybe_await(rollback(session))
        return
    rollbacker = getattr(session, 'rollback', None)
    if callable(rollbacker):
        await _maybe_await(rollbacker())


def _acquire_connection(
    pool: Any,
    acquire: Optional[Callable[[Any], Any]],
) -> Any:
    if acquire is not None:
        return acquire(pool)
    for name in ('acquire', 'connect', 'getconn'):
        method = getattr(pool, name, None)
        if callable(method):
            return method()
    raise AttributeError('pool acquire method not found')


def _release_connection(
    pool: Any,
    connection: Any,
    release: Optional[Callable[[Any, Any], Any]],
) -> None:
    if release is not None:
        release(pool, connection)
        return
    for name in ('release', 'putconn'):
        method = getattr(pool, name, None)
        if callable(method):
            method(connection)
            return
    closer = getattr(connection, 'close', None)
    if callable(closer):
        closer()


async def _acquire_connection_async(
    pool: Any,
    acquire: Optional[Callable[[Any], Any]],
) -> Any:
    if acquire is not None:
        return await _maybe_await(acquire(pool))
    for name in ('acquire', 'connect', 'getconn'):
        method = getattr(pool, name, None)
        if callable(method):
            return await _maybe_await(method())
    raise AttributeError('pool acquire method not found')


async def _release_connection_async(
    pool: Any,
    connection: Any,
    release: Optional[Callable[[Any, Any], Any]],
) -> None:
    if release is not None:
        await _maybe_await(release(pool, connection))
        return
    for name in ('release', 'putconn'):
        method = getattr(pool, name, None)
        if callable(method):
            await _maybe_await(method(connection))
            return
    closer = getattr(connection, 'close', None)
    if callable(closer):
        await _maybe_await(closer())

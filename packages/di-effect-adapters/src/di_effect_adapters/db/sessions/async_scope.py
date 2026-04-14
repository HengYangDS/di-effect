"""Async session scope helpers for database integrations.

Responsibility: Bind async sessions and connections to request scopes.
Usage: Use to manage async session/transaction lifecycle.
Boundary: No pooling or sync session management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import AsyncIterator
from typing import Awaitable
from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_compat.contextlib import asynccontextmanager
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.scope.builder import context_builder
from di_effect_adapters.db.sessions._session_connection_ops import _acquire_connection_async
from di_effect_adapters.db.sessions._session_connection_ops import _close_session_async
from di_effect_adapters.db.sessions._session_connection_ops import _commit_session_async
from di_effect_adapters.db.sessions._session_connection_ops import _maybe_await
from di_effect_adapters.db.sessions._session_connection_ops import _release_connection_async
from di_effect_adapters.db.sessions._session_connection_ops import _rollback_session_async
from di_effect_adapters.db.sessions.constants import DEFAULT_CONNECTION_KEY
from di_effect_adapters.db.sessions.constants import DEFAULT_SESSION_KEY

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'async_session_scope',
    'async_transaction_scope',
    'async_connection_scope',
]

# ============================================================================
# Public API
# ============================================================================


@asynccontextmanager
async def async_session_scope(
    factory: Callable[[], Awaitable[Any]],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    close: Optional[Callable[[Any], Any]] = None,
) -> AsyncIterator[Any]:
    """Bind an async session to the request scope.

    Args:
        factory (Callable[[], Awaitable[Any]]): Factory producing the session object.
        key (str): Scope binding key for the session.
        bindings (Optional[Mapping[str, object]]): Optional scope bindings to seed.
        close (Optional[Callable[[Any], Any]]): Optional session close hook.

    Yields:
        Any: Active session bound to the request scope.
    """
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
) -> AsyncIterator[Any]:
    """Bind an async session and manage transaction commit/rollback.

    Args:
        factory (Callable[[], Awaitable[Any]]): Factory producing the session object.
        key (str): Scope binding key for the session.
        bindings (Optional[Mapping[str, object]]): Optional scope bindings to seed.
        close (Optional[Callable[[Any], Any]]): Optional session close hook.
        commit (Optional[Callable[[Any], Any]]): Optional transaction commit hook.
        rollback (Optional[Callable[[Any], Any]]): Optional transaction rollback hook.

    Yields:
        Any: Active transactional session bound to the request scope.

    Raises:
        DEFAULT_SAFE_EXCEPTIONS: If the managed transaction body raises a safe exception.
    """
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
) -> AsyncIterator[Any]:
    """Bind an async connection from a pool to the request scope.

    Args:
        pool (Any): Connection pool used to acquire a connection.
        key (str): Scope binding key for the connection.
        bindings (Optional[Mapping[str, object]]): Optional scope bindings to seed.
        acquire (Optional[Callable[[Any], Any]]): Optional connection acquisition hook.
        release (Optional[Callable[[Any, Any], Any]]): Optional connection release hook.

    Yields:
        Any: Active connection bound to the request scope.
    """
    connection = await _acquire_connection_async(pool, acquire)
    builder = context_builder(key, bindings)
    with builder.scope(connection):
        try:
            yield connection
        finally:
            await _release_connection_async(pool, connection, release)

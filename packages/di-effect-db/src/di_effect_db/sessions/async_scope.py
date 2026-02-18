"""Async session scope helpers for database integrations.

Responsibility: Bind async sessions and connections to request scopes.
Usage: Use to manage async session/transaction lifecycle.
Boundary: No pooling or sync session management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Awaitable
from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_compat.contextlib import asynccontextmanager
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.scope.builder import context_builder
from di_effect_db.sessions._helpers import _acquire_connection_async
from di_effect_db.sessions._helpers import _close_session_async
from di_effect_db.sessions._helpers import _commit_session_async
from di_effect_db.sessions._helpers import _maybe_await
from di_effect_db.sessions._helpers import _release_connection_async
from di_effect_db.sessions._helpers import _rollback_session_async
from di_effect_db.sessions.constants import DEFAULT_CONNECTION_KEY
from di_effect_db.sessions.constants import DEFAULT_SESSION_KEY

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

"""Async database-session request bindings.

Responsibility: Bind async sessions and connections to request scopes.
Usage: Use to manage async session and transaction request binding.
Boundary: No sync session management or request lookup helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import AsyncIterator
from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Mapping

from di_effect_adapters.database.sessions.awaitables import maybe_await
from di_effect_adapters.database.sessions.connection import acquire_connection_async
from di_effect_adapters.database.sessions.connection import release_connection_async
from di_effect_adapters.database.sessions.hooks import close_session_async
from di_effect_adapters.database.sessions.hooks import commit_session_async
from di_effect_adapters.database.sessions.hooks import rollback_session_async
from di_effect_adapters.database.sessions.keys import DEFAULT_CONNECTION_KEY
from di_effect_adapters.database.sessions.keys import DEFAULT_SESSION_KEY
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.scope.builder import context_builder
from di_effect_foundation.stdlib.contextlib import asynccontextmanager

# ============================================================================
# Public API
# ============================================================================


@asynccontextmanager
async def async_session_scope(
    factory: Callable[[], Awaitable[object]],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Mapping[str, object] | None = None,
    close: Callable[[object], object] | None = None,
) -> AsyncIterator[object]:
    """Bind an async session to the request scope."""
    session = await maybe_await(factory())
    builder = context_builder(key, bindings)
    with builder.scope(session):
        try:
            yield session
        finally:
            await close_session_async(session, close)


@asynccontextmanager
async def async_transaction_scope(
    factory: Callable[[], Awaitable[object]],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Mapping[str, object] | None = None,
    close: Callable[[object], object] | None = None,
    commit: Callable[[object], object] | None = None,
    rollback: Callable[[object], object] | None = None,
) -> AsyncIterator[object]:
    """Bind an async session and manage transaction commit/rollback."""
    session = await maybe_await(factory())
    builder = context_builder(key, bindings)
    with builder.scope(session):
        try:
            yield session
        except DEFAULT_SAFE_EXCEPTIONS:
            await rollback_session_async(session, rollback)
            raise
        else:
            await commit_session_async(session, commit)
        finally:
            await close_session_async(session, close)


@asynccontextmanager
async def async_connection_scope(
    pool: object,
    *,
    key: str = DEFAULT_CONNECTION_KEY,
    bindings: Mapping[str, object] | None = None,
    acquire: Callable[[object], object] | None = None,
    release: Callable[[object, object], object] | None = None,
) -> AsyncIterator[object]:
    """Bind an async connection from a pool to the request scope."""
    connection = await acquire_connection_async(pool, acquire)
    builder = context_builder(key, bindings)
    with builder.scope(connection):
        try:
            yield connection
        finally:
            await release_connection_async(pool, connection, release)

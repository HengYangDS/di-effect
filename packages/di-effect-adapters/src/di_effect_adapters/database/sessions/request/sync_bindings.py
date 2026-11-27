"""Sync database-session request bindings.

Responsibility: Bind sync sessions and connections to request scopes.
Usage: Use to manage sync session and transaction request binding.
Boundary: No async session management or request lookup helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Mapping
from contextlib import contextmanager

from di_effect_adapters.database.sessions.connection import acquire_connection
from di_effect_adapters.database.sessions.connection import release_connection
from di_effect_adapters.database.sessions.hooks import close_session
from di_effect_adapters.database.sessions.hooks import commit_session
from di_effect_adapters.database.sessions.hooks import rollback_session
from di_effect_adapters.database.sessions.keys import DEFAULT_CONNECTION_KEY
from di_effect_adapters.database.sessions.keys import DEFAULT_SESSION_KEY
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.scope.builder import context_builder

# ============================================================================
# Public API
# ============================================================================


@contextmanager
def session_scope(
    factory: Callable[[], object],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Mapping[str, object] | None = None,
    close: Callable[[object], object] | None = None,
) -> Generator[object, None, None]:
    """Bind a session to the request scope."""
    session = factory()
    builder = context_builder(key, bindings)
    with builder.scope(session):
        try:
            yield session
        finally:
            close_session(session, close)


@contextmanager
def transaction_scope(
    factory: Callable[[], object],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Mapping[str, object] | None = None,
    close: Callable[[object], object] | None = None,
    commit: Callable[[object], object] | None = None,
    rollback: Callable[[object], object] | None = None,
) -> Generator[object, None, None]:
    """Bind a session and manage transaction commit/rollback."""
    session = factory()
    builder = context_builder(key, bindings)
    with builder.scope(session):
        try:
            yield session
        except DEFAULT_SAFE_EXCEPTIONS:
            rollback_session(session, rollback)
            raise
        else:
            commit_session(session, commit)
        finally:
            close_session(session, close)


@contextmanager
def connection_scope(
    pool: object,
    *,
    key: str = DEFAULT_CONNECTION_KEY,
    bindings: Mapping[str, object] | None = None,
    acquire: Callable[[object], object] | None = None,
    release: Callable[[object, object], object] | None = None,
) -> Generator[object, None, None]:
    """Bind a connection from a pool to the request scope."""
    connection = acquire_connection(pool, acquire)
    builder = context_builder(key, bindings)
    with builder.scope(connection):
        try:
            yield connection
        finally:
            release_connection(pool, connection, release)

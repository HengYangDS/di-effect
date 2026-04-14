"""Session scope helpers for database integrations.

Responsibility: Bind sessions and connections to request scopes.
Usage: Use to manage sync session/transaction lifecycle.
Boundary: No pooling or async session management.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional

from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.scope.builder import context_builder
from di_effect_adapters.db.sessions._session_connection_ops import _acquire_connection
from di_effect_adapters.db.sessions._session_connection_ops import _close_session
from di_effect_adapters.db.sessions._session_connection_ops import _commit_session
from di_effect_adapters.db.sessions._session_connection_ops import _release_connection
from di_effect_adapters.db.sessions._session_connection_ops import _rollback_session
from di_effect_adapters.db.sessions.constants import DEFAULT_CONNECTION_KEY
from di_effect_adapters.db.sessions.constants import DEFAULT_SESSION_KEY

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'session_scope',
    'transaction_scope',
    'connection_scope',
    'get_session',
    'get_connection',
]

# ============================================================================
# Public API
# ============================================================================


@contextmanager
def session_scope(
    factory: Callable[[], Any],
    *,
    key: str = DEFAULT_SESSION_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    close: Optional[Callable[[Any], Any]] = None,
) -> Iterator[Any]:
    """Bind a session to the request scope.

    Args:
        factory (Callable[[], Any]): Input factory.
        key (str): Lookup key.
        bindings (Optional[Mapping[str, object]]): Input bindings.
        close (Optional[Callable[[Any], Any]]): Input close.

    Yields:
        Any: Computed result.
    """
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
    """Bind a session and manage transaction commit/rollback.

    Args:
        factory (Callable[[], Any]): Input factory.
        key (str): Lookup key.
        bindings (Optional[Mapping[str, object]]): Input bindings.
        close (Optional[Callable[[Any], Any]]): Input close.
        commit (Optional[Callable[[Any], Any]]): Input commit.
        rollback (Optional[Callable[[Any], Any]]): Input rollback.

    Yields:
        Any: Computed result.

    Raises:
        DEFAULT_SAFE_EXCEPTIONS: Raised when the operation fails.
    """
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
    """Bind a connection from a pool to the request scope.

    Args:
        pool (Any): Input pool.
        key (str): Lookup key.
        bindings (Optional[Mapping[str, object]]): Input bindings.
        acquire (Optional[Callable[[Any], Any]]): Input acquire.
        release (Optional[Callable[[Any, Any], Any]]): Input release.

    Yields:
        Any: Computed result.
    """
    connection = _acquire_connection(pool, acquire)
    builder = context_builder(key, bindings)
    with builder.scope(connection):
        try:
            yield connection
        finally:
            _release_connection(pool, connection, release)


def get_session(key: str = DEFAULT_SESSION_KEY) -> Optional[Any]:
    """Return the current session from the request scope.

    Args:
        key (str): Lookup key.

    Returns:
        Optional[Any]: Computed result.
    """
    return context_builder(key).get()


def get_connection(key: str = DEFAULT_CONNECTION_KEY) -> Optional[Any]:
    """Return the current connection from the request scope.

    Args:
        key (str): Lookup key.

    Returns:
        Optional[Any]: Computed result.
    """
    return context_builder(key).get()

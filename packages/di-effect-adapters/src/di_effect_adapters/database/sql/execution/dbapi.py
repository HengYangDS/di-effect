"""DB-API execution boundary helpers.

Responsibility: Type and normalize DB-API-like connection and cursor objects.
Usage: Import when adapters accept driver-supplied SQL connections or cursors.
Boundary: No dependency loading, SQL construction, result modeling, or transaction policy.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from typing import Protocol
from typing import cast

from di_effect_core.optional.core import require_callable

# ============================================================================
# Protocols
# ============================================================================


class DbApiCursor(Protocol):
    """Minimal DB-API cursor protocol used by SQL adapters."""

    def execute(self, operation: str, parameters: object = None) -> object:
        """Execute one SQL operation."""

    def fetchall(self) -> Iterable[tuple[object, ...]]:
        """Return all rows from the cursor."""

    def fetchone(self) -> tuple[object, ...] | None:
        """Return one row from the cursor."""


class DbApiConnection(Protocol):
    """Minimal DB-API connection protocol used by SQL adapters."""

    def cursor(self) -> DbApiCursor:
        """Open a DB-API cursor."""


# ============================================================================
# Public API
# ============================================================================


def dbapi_connection(value: object, *, label: str) -> DbApiConnection:
    """Return a DB-API-like connection after validating its cursor boundary."""
    require_callable(getattr(value, "cursor", None), message=f"{label} cursor not found")
    return cast("DbApiConnection", value)


def dbapi_cursor(value: object, *, label: str) -> DbApiCursor:
    """Return a DB-API-like cursor after validating its execution boundary."""
    require_callable(getattr(value, "execute", None), message=f"{label} execute not found")
    return cast("DbApiCursor", value)


def open_dbapi_cursor(connection: DbApiConnection, *, label: str) -> DbApiCursor:
    """Open and validate one cursor from a DB-API-like connection."""
    return dbapi_cursor(connection.cursor(), label=label)


def commit_connection(connection: object) -> None:
    """Commit when the connection supports commit semantics."""
    commit = getattr(connection, "commit", None)
    if callable(commit):
        commit()


def rollback_connection(connection: object) -> None:
    """Roll back when the connection supports rollback semantics."""
    rollback = getattr(connection, "rollback", None)
    if callable(rollback):
        rollback()


def close_cursor(cursor: object) -> None:
    """Close a cursor when the driver exposes close semantics."""
    close = getattr(cursor, "close", None)
    if callable(close):
        close()


def close_connection(connection: object) -> None:
    """Close a connection when the driver exposes close semantics."""
    close = getattr(connection, "close", None)
    if callable(close):
        close()

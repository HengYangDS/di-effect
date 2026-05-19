"""Cursor helpers for ADBC execution.

Responsibility: Normalize params and encapsulate cursor open/fetch/close behavior.
Usage: Import within ADBC executors that operate on DBAPI-like cursor objects.
Boundary: No dependency loading or connection construction.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.optional.core import require_callable
from di_effect_foundation.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def normalize_params(params: Mapping[str, object] | None) -> Mapping[str, object]:
    """Normalize SQL parameters to a concrete mapping."""
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError('params must be a mapping')
    return dict(params)


def open_cursor(connection: object) -> DynamicValue:
    """Open a cursor from a DBAPI-like connection."""
    cursor_factory = getattr(connection, 'cursor', None)
    cursor_factory = require_callable(cursor_factory, message='adbc connection cursor not found')
    cursor = cursor_factory()
    if cursor is None:
        raise AttributeError('adbc connection cursor not available')
    return cursor


def fetch_cursor_result(cursor: DynamicValue) -> object:
    """Fetch rows from a cursor using Arrow first, then DBAPI fallback."""
    fetch_arrow = getattr(cursor, 'fetch_arrow_table', None)
    if callable(fetch_arrow):
        return fetch_arrow()
    fetchall = getattr(cursor, 'fetchall', None)
    if callable(fetchall):
        return fetchall()
    raise AttributeError('adbc cursor fetch method not found')


def close_cursor(cursor: DynamicValue) -> None:
    """Close a cursor when the driver supports it."""
    closer = getattr(cursor, 'close', None)
    if callable(closer):
        try:
            closer()
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return

"""Shared helpers for session and connection scopes.

Responsibility: Implement reusable close/commit/rollback/await helpers.
Usage: Internal to di_effect_db.sessions submodules.
Boundary: No scope management or pooling logic.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from typing import Any
from typing import Callable
from typing import Optional

# ============================================================================
# Private Helpers
# ============================================================================


def _close_session(session: Any, close: Optional[Callable[[Any], Any]]) -> None:
    """Internal helper for close session."""
    if close is not None:
        close(session)
        return
    closer = getattr(session, 'close', None)
    if callable(closer):
        closer()


def _commit_session(session: Any, commit: Optional[Callable[[Any], Any]]) -> None:
    """Internal helper for commit session."""
    if commit is not None:
        commit(session)
        return
    committer = getattr(session, 'commit', None)
    if callable(committer):
        committer()


def _rollback_session(session: Any, rollback: Optional[Callable[[Any], Any]]) -> None:
    """Internal helper for rollback session."""
    if rollback is not None:
        rollback(session)
        return
    rollbacker = getattr(session, 'rollback', None)
    if callable(rollbacker):
        rollbacker()


async def _maybe_await(value: Any) -> Any:
    """Internal helper for maybe await."""
    if inspect.isawaitable(value):
        return await value
    return value


async def _close_session_async(session: Any, close: Optional[Callable[[Any], Any]]) -> None:
    """Internal helper for close session async."""
    if close is not None:
        await _maybe_await(close(session))
        return
    closer = getattr(session, 'close', None)
    if callable(closer):
        await _maybe_await(closer())


async def _commit_session_async(session: Any, commit: Optional[Callable[[Any], Any]]) -> None:
    """Internal helper for commit session async."""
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
    """Internal helper for rollback session async."""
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
    """Internal helper for acquire connection."""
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
    """Internal helper for release connection."""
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
    """Internal helper for acquire connection async."""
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
    """Internal helper for release connection async."""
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

"""Database-session lifecycle hook helpers.

Responsibility: Implement close, commit, and rollback behavior for sync and async sessions.
Usage: Internal to database session scope helpers.
Boundary: No scope binding or connection pool lease logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Optional

from di_effect_adapters.database.sessions.awaitables import maybe_await

# ============================================================================
# Public API
# ============================================================================


def close_session(session: object, close: Optional[Callable[[object], object]]) -> None:
    """Close a session when a close hook or close method exists."""
    _call_session_hook(session, hook_name='close', hook=close)


def commit_session(session: object, commit: Optional[Callable[[object], object]]) -> None:
    """Commit a session when a commit hook or commit method exists."""
    _call_session_hook(session, hook_name='commit', hook=commit)


def rollback_session(session: object, rollback: Optional[Callable[[object], object]]) -> None:
    """Rollback a session when a rollback hook or rollback method exists."""
    _call_session_hook(session, hook_name='rollback', hook=rollback)


async def close_session_async(
    session: object,
    close: Optional[Callable[[object], object]],
) -> None:
    """Close a sync or async session."""
    await _call_session_hook_async(session, hook_name='close', hook=close)


async def commit_session_async(
    session: object,
    commit: Optional[Callable[[object], object]],
) -> None:
    """Commit a sync or async session."""
    await _call_session_hook_async(session, hook_name='commit', hook=commit)


async def rollback_session_async(
    session: object,
    rollback: Optional[Callable[[object], object]],
) -> None:
    """Rollback a sync or async session."""
    await _call_session_hook_async(session, hook_name='rollback', hook=rollback)


# ============================================================================
# Private Helpers
# ============================================================================


def _call_session_hook(
    session: object,
    *,
    hook_name: str,
    hook: Optional[Callable[[object], object]],
) -> None:
    """Invoke a sync session hook or its default method when available."""
    if hook is not None:
        hook(session)
        return
    method = getattr(session, hook_name, None)
    if callable(method):
        method()


async def _call_session_hook_async(
    session: object,
    *,
    hook_name: str,
    hook: Optional[Callable[[object], object]],
) -> None:
    """Invoke a session hook that may be sync or async."""
    if hook is not None:
        await maybe_await(hook(session))
        return
    method = getattr(session, hook_name, None)
    if callable(method):
        await maybe_await(method())

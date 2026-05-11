"""Database-session connection leasing helpers.

Responsibility: Acquire and release sync or async connections from pools.
Usage: Internal to database session scope helpers.
Boundary: No scope binding or session lifecycle behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Optional
from typing import Sequence

from di_effect_adapters.database.sessions.awaitables import maybe_await

# ============================================================================
# Types and Constants
# ============================================================================

_ACQUIRE_METHOD_NAMES = ('acquire', 'connect', 'getconn')
_RELEASE_METHOD_NAMES = ('release', 'putconn')

# ============================================================================
# Public API
# ============================================================================


def acquire_connection(
    pool: object,
    acquire: Optional[Callable[[object], object]],
) -> object:
    """Acquire a connection from a pool or compatible factory."""
    if acquire is not None:
        return acquire(pool)
    method = _find_first_callable(pool, _ACQUIRE_METHOD_NAMES)
    if method is None:
        raise AttributeError('pool acquire method not found')
    return method()


def release_connection(
    pool: object,
    connection: object,
    release: Optional[Callable[[object, object], object]],
) -> None:
    """Release a connection back to the pool when possible."""
    if release is not None:
        release(pool, connection)
        return
    method = _find_first_callable(pool, _RELEASE_METHOD_NAMES)
    if method is not None:
        method(connection)
        return
    closer = getattr(connection, 'close', None)
    if callable(closer):
        closer()


async def acquire_connection_async(
    pool: object,
    acquire: Optional[Callable[[object], object]],
) -> object:
    """Acquire a connection from a pool using sync or async hooks."""
    if acquire is not None:
        return await maybe_await(acquire(pool))
    method = _find_first_callable(pool, _ACQUIRE_METHOD_NAMES)
    if method is None:
        raise AttributeError('pool acquire method not found')
    return await maybe_await(method())


async def release_connection_async(
    pool: object,
    connection: object,
    release: Optional[Callable[[object, object], object]],
) -> None:
    """Release a connection back to a pool using sync or async hooks."""
    if release is not None:
        await maybe_await(release(pool, connection))
        return
    method = _find_first_callable(pool, _RELEASE_METHOD_NAMES)
    if method is not None:
        await maybe_await(method(connection))
        return
    closer = getattr(connection, 'close', None)
    if callable(closer):
        await maybe_await(closer())


# ============================================================================
# Private Helpers
# ============================================================================


def _find_first_callable(
    target: object, method_names: Sequence[str]
) -> Optional[Callable[..., object]]:
    """Return the first callable attribute matching the given names."""
    for name in method_names:
        method = getattr(target, name, None)
        if callable(method):
            return method
    return None

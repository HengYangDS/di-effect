"""Async scope cache helpers.

Responsibility: Provide async cache operations so scope management stays focused.
Usage: Internal helpers used by ScopeManager for async scoped resolution.
Boundary: No injector resolution or registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextvars
from typing import AsyncContextManager
from typing import Awaitable
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.scope.context import _SCOPE_MISSING
from di_effect_core.scope.runtime.instances import require_active_scope
from di_effect_core.scope.runtime.waiters import create_waiter
from di_effect_core.scope.runtime.waiters import fail_waiter

# ============================================================================
# Public API
# ============================================================================


async def get_or_create_singleton_async(
    *,
    key: DepKey,
    create_instance: Callable[[], Awaitable[object]],
    get_singletons: Callable[[], MapBackend[DepKey, object]],
    set_singletons: Callable[[MapBackend[DepKey, object]], None],
    max_singletons: Optional[int],
    lock: Optional[AsyncContextManager[object]],
    waiters: Dict[object, asyncio.Future],
) -> object:
    """Return or create singleton async (None is a valid cached value)."""
    cached, waiter, is_creator = await _resolve_singleton_creation_state(
        key=key,
        get_singletons=get_singletons,
        max_singletons=max_singletons,
        lock=lock,
        waiters=waiters,
    )
    if cached is not _SCOPE_MISSING:
        return cached
    if waiter is None:
        raise ContractError('Async singleton waiter missing')
    if not is_creator:
        return await waiter
    try:
        instance = await create_instance()
    except asyncio.CancelledError as exc:
        fail_waiter(waiter, exc)
        raise
    except Exception as exc:
        fail_waiter(waiter, exc)
        raise
    else:
        await _store_singleton_instance(
            key=key,
            instance=instance,
            get_singletons=get_singletons,
            set_singletons=set_singletons,
            lock=lock,
        )
        waiter.set_result(instance)
        return instance
    finally:
        await _pop_waiter(waiters, key, lock=lock)


async def get_or_create_scoped_async(
    *,
    key: DepKey,
    create_instance: Callable[[], Awaitable[object]],
    getter: Callable[[DepKey], object],
    setter: Callable[[DepKey, object], None],
    current_var: contextvars.ContextVar,
    error_message: str,
    waiters: Dict[object, asyncio.Future],
    scope_id_getter: Callable[[], object],
    lock: Optional[AsyncContextManager[object]],
) -> object:
    """Return or create scoped async (None is a valid cached value)."""
    cached, waiter_key, waiter, is_creator = await _resolve_scoped_creation_state(
        key=key,
        getter=getter,
        current_var=current_var,
        error_message=error_message,
        scope_id_getter=scope_id_getter,
        lock=lock,
        waiters=waiters,
    )
    if cached is not _SCOPE_MISSING:
        return cached
    if waiter is None:
        raise ContractError('Async scoped waiter missing')
    if not is_creator:
        return await waiter
    try:
        created = await create_instance()
        setter(key, created)
    except asyncio.CancelledError as exc:
        fail_waiter(waiter, exc)
        raise
    except Exception as exc:
        fail_waiter(waiter, exc)
        raise
    else:
        waiter.set_result(created)
        return created
    finally:
        await _pop_waiter(waiters, waiter_key, lock=lock)


# ============================================================================
# Private Helpers
# ============================================================================


def _check_singleton_limit(
    singletons: MapBackend[DepKey, object], max_singletons: Optional[int]
) -> None:
    if max_singletons is None:
        return
    if len(singletons) >= max_singletons:
        from di_effect_core.exceptions.runtime.capacity import CacheSizeExceededError

        raise CacheSizeExceededError(cache_size=len(singletons) + 1, limit=max_singletons)


def _resolve_singleton_creation_state_unlocked(
    *,
    key: DepKey,
    get_singletons: Callable[[], MapBackend[DepKey, object]],
    max_singletons: Optional[int],
    waiters: Dict[object, asyncio.Future],
) -> Tuple[object, Optional[asyncio.Future], bool]:
    """Return cached singleton value or waiter registration state."""
    singletons = get_singletons()
    cached = singletons.get(key, _SCOPE_MISSING)
    if cached is not _SCOPE_MISSING:
        return cached, None, False
    waiter = waiters.get(key)
    if waiter is not None:
        return _SCOPE_MISSING, waiter, False
    _check_singleton_limit(singletons, max_singletons)
    waiter = create_waiter()
    waiters[key] = waiter
    return _SCOPE_MISSING, waiter, True


async def _resolve_singleton_creation_state(
    *,
    key: DepKey,
    get_singletons: Callable[[], MapBackend[DepKey, object]],
    max_singletons: Optional[int],
    lock: Optional[AsyncContextManager[object]],
    waiters: Dict[object, asyncio.Future],
) -> Tuple[object, Optional[asyncio.Future], bool]:
    """Resolve singleton cache and waiter state under the optional lock."""
    if lock is None:
        return _resolve_singleton_creation_state_unlocked(
            key=key,
            get_singletons=get_singletons,
            max_singletons=max_singletons,
            waiters=waiters,
        )
    async with lock:
        return _resolve_singleton_creation_state_unlocked(
            key=key,
            get_singletons=get_singletons,
            max_singletons=max_singletons,
            waiters=waiters,
        )


async def _store_singleton_instance(
    *,
    key: DepKey,
    instance: object,
    get_singletons: Callable[[], MapBackend[DepKey, object]],
    set_singletons: Callable[[MapBackend[DepKey, object]], None],
    lock: Optional[AsyncContextManager[object]],
) -> None:
    """Persist one created singleton while preserving the lock contract."""
    if lock is None:
        current = get_singletons()
        set_singletons(current.set(key, instance))
        return
    async with lock:
        current = get_singletons()
        set_singletons(current.set(key, instance))


def _resolve_scoped_creation_state_unlocked(
    *,
    key: DepKey,
    getter: Callable[[DepKey], object],
    current_var: contextvars.ContextVar,
    error_message: str,
    scope_id_getter: Callable[[], object],
    waiters: Dict[object, asyncio.Future],
) -> Tuple[object, object, Optional[asyncio.Future], bool]:
    """Return cached scoped value or waiter registration state."""
    instance = getter(key)
    if instance is not _SCOPE_MISSING:
        return instance, None, None, False
    require_active_scope(current_var, error_message)
    scope_token = scope_id_getter()
    if scope_token is None:
        raise ContractError('Scope token missing for active scope')
    waiter_key = (scope_token, key)
    waiter = waiters.get(waiter_key)
    if waiter is not None:
        return _SCOPE_MISSING, waiter_key, waiter, False
    waiter = create_waiter()
    waiters[waiter_key] = waiter
    return _SCOPE_MISSING, waiter_key, waiter, True


async def _resolve_scoped_creation_state(
    *,
    key: DepKey,
    getter: Callable[[DepKey], object],
    current_var: contextvars.ContextVar,
    error_message: str,
    scope_id_getter: Callable[[], object],
    lock: Optional[AsyncContextManager[object]],
    waiters: Dict[object, asyncio.Future],
) -> Tuple[object, object, Optional[asyncio.Future], bool]:
    """Resolve scoped cache and waiter state under the optional lock."""
    if lock is None:
        return _resolve_scoped_creation_state_unlocked(
            key=key,
            getter=getter,
            current_var=current_var,
            error_message=error_message,
            scope_id_getter=scope_id_getter,
            waiters=waiters,
        )
    async with lock:
        return _resolve_scoped_creation_state_unlocked(
            key=key,
            getter=getter,
            current_var=current_var,
            error_message=error_message,
            scope_id_getter=scope_id_getter,
            waiters=waiters,
        )


async def _pop_waiter(
    waiters: Dict[object, asyncio.Future],
    key: object,
    *,
    lock: Optional[AsyncContextManager[object]],
) -> None:
    """Remove one waiter entry while respecting the optional lock."""
    if lock is None:
        waiters.pop(key, None)
        return
    async with lock:
        waiters.pop(key, None)

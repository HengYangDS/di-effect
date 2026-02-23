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
from typing import Any
from typing import Optional

from di_effect_core.exceptions.contract import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.scope.context import SCOPE_MISSING
from di_effect_core.scope.state import _create_waiter
from di_effect_core.scope.state import _fail_waiter
from di_effect_core.scope.state import _require_scope

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _check_singleton_limit(singletons: Any, max_singletons: Optional[int]) -> None:
    if max_singletons is None:
        return
    if len(singletons) >= max_singletons:
        from di_effect_core.exceptions.resource import CacheSizeExceededError

        raise CacheSizeExceededError(cache_size=len(singletons) + 1, limit=max_singletons)


async def _get_or_create_singleton_async(  # noqa: C901, PLR0912 - explicit lifecycle handling
    *,
    key: DepKey,
    create_instance,
    get_singletons,
    set_singletons,
    max_singletons: Optional[int],
    lock: Optional[Any],
    waiters: dict,
) -> Any:
    """Return or create singleton async (None is a valid cached value).

    Raises:
        ContractError: If the waiter lifecycle is inconsistent.
        asyncio.CancelledError: If creation is cancelled.
        Exception: Propagated from ``create_instance``.
    """  # noqa: DOC502
    singletons = get_singletons()
    cached = singletons.get(key, SCOPE_MISSING)
    if cached is not SCOPE_MISSING:
        return cached

    if lock is not None:
        async with lock:
            singletons = get_singletons()
            cached = singletons.get(key, SCOPE_MISSING)
            if cached is not SCOPE_MISSING:
                return cached
            waiter = waiters.get(key)
            if waiter is None:
                _check_singleton_limit(singletons, max_singletons)
                waiter = _create_waiter()
                waiters[key] = waiter
                is_creator = True
            else:
                is_creator = False
    else:
        waiter = waiters.get(key)
        if waiter is None:
            _check_singleton_limit(singletons, max_singletons)
            waiter = _create_waiter()
            waiters[key] = waiter
            is_creator = True
        else:
            is_creator = False

    if not is_creator:
        return await waiter

    if waiter is None:
        raise ContractError('Async singleton waiter missing')

    try:
        instance = await create_instance()
    except asyncio.CancelledError as exc:
        _fail_waiter(waiter, exc)
        raise
    except Exception as exc:
        _fail_waiter(waiter, exc)
        raise
    else:
        if lock is not None:
            async with lock:
                current = get_singletons()
                set_singletons(current.set(key, instance))
        else:
            current = get_singletons()
            set_singletons(current.set(key, instance))
        waiter.set_result(instance)
        return instance
    finally:
        if lock is not None:
            async with lock:
                waiters.pop(key, None)
        else:
            waiters.pop(key, None)


async def _get_or_create_scoped_async(  # noqa: C901, PLR0912 - explicit lifecycle handling
    *,
    key: DepKey,
    create_instance,
    getter,
    setter,
    current_var: contextvars.ContextVar,
    error_message: str,
    waiters: dict,
    scope_id_getter,
    lock: Optional[Any],
) -> Any:
    """Return or create scoped async (None is a valid cached value).

    Raises:
        ContractError: If the waiter lifecycle or scope token is inconsistent.
        asyncio.CancelledError: If creation is cancelled.
        Exception: Propagated from ``create_instance``.
    """  # noqa: DOC502
    instance = getter(key)
    if instance is not SCOPE_MISSING:
        return instance
    _require_scope(current_var, error_message)
    scope_token = scope_id_getter()
    if scope_token is None:
        raise ContractError('Scope token missing for active scope')
    waiter_key = (scope_token, key)

    if lock is not None:
        async with lock:
            instance = getter(key)
            if instance is not SCOPE_MISSING:
                return instance
            _require_scope(current_var, error_message)
            waiter = waiters.get(waiter_key)
            if waiter is None:
                waiter = _create_waiter()
                waiters[waiter_key] = waiter
                is_creator = True
            else:
                is_creator = False
    else:
        waiter = waiters.get(waiter_key)
        if waiter is None:
            waiter = _create_waiter()
            waiters[waiter_key] = waiter
            is_creator = True
        else:
            is_creator = False

    if not is_creator:
        return await waiter

    if waiter is None:
        raise ContractError('Async scoped waiter missing')

    try:
        created = await create_instance()
        setter(key, created)
    except asyncio.CancelledError as exc:
        _fail_waiter(waiter, exc)
        raise
    except Exception as exc:
        _fail_waiter(waiter, exc)
        raise
    else:
        waiter.set_result(created)
        return created
    finally:
        if lock is not None:
            async with lock:
                waiters.pop(waiter_key, None)
        else:
            waiters.pop(waiter_key, None)

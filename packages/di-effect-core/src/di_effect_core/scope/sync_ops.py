"""Sync scope cache helpers.

Responsibility: Provide sync cache operations so scope management stays focused.
Usage: Internal helpers used by ScopeManager for scoped resolution.
Boundary: No injector resolution or registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
from typing import Any
from typing import Callable
from typing import Optional

from di_effect_core.keys.core import DepKey
from di_effect_core.scope.context import SCOPE_MISSING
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


def _get_or_create_singleton(
    *,
    key: DepKey,
    create_instance: Callable[[], Any],
    get_singletons: Callable[[], Any],
    set_singletons: Callable[[Any], Any],
    max_singletons: Optional[int],
    lock: Optional[Any],
) -> Any:
    """Return or create singleton (None is a valid cached value).

    Args:
        key (DepKey): Dependency key to resolve.
        create_instance (Callable[[], Any]): Factory creating the instance.
        get_singletons (Callable[[], Any]): Getter for the singleton cache snapshot.
        set_singletons (Callable[[Any], Any]): Setter for the singleton cache snapshot.
        max_singletons (Optional[int]): Optional singleton cache size limit.
        lock (Optional[Any]): Optional lock guarding singleton creation.

    Returns:
        Any: Resolved singleton instance.
    """
    singletons = get_singletons()
    cached = singletons.get(key, SCOPE_MISSING)
    if cached is not SCOPE_MISSING:
        return cached

    if lock is not None:
        with lock:
            singletons = get_singletons()
            cached = singletons.get(key, SCOPE_MISSING)
            if cached is not SCOPE_MISSING:
                return cached
            _check_singleton_limit(singletons, max_singletons)
            instance = create_instance()
            current = get_singletons()
            set_singletons(current.set(key, instance))
            return instance

    _check_singleton_limit(singletons, max_singletons)
    instance = create_instance()
    current = get_singletons()
    set_singletons(current.set(key, instance))
    return instance


def _get_or_create_scoped(
    *,
    key: DepKey,
    create_instance: Callable[[], Any],
    getter: Callable[[DepKey], Any],
    setter: Callable[[DepKey, Any], Any],
    current_var: contextvars.ContextVar,
    error_message: str,
    lock: Optional[Any],
) -> Any:
    """Return or create scoped (None is a valid cached value).

    Args:
        key (DepKey): Dependency key to resolve.
        create_instance (Callable[[], Any]): Factory creating the instance.
        getter (Callable[[DepKey], Any]): Getter for scoped cache values.
        setter (Callable[[DepKey, Any], Any]): Setter for scoped cache values.
        current_var (contextvars.ContextVar): Active scope context variable.
        error_message (str): Error message used when no scope is active.
        lock (Optional[Any]): Optional lock guarding scoped creation.

    Returns:
        Any: Resolved scoped instance.
    """
    instance = getter(key)
    if instance is not SCOPE_MISSING:
        return instance
    _require_scope(current_var, error_message)
    if lock is not None:
        with lock:
            instance = getter(key)
            if instance is not SCOPE_MISSING:
                return instance
            _require_scope(current_var, error_message)
            created = create_instance()
            setter(key, created)
            return created
    created = create_instance()
    setter(key, created)
    return created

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
    create_instance,
    get_singletons,
    set_singletons,
    max_singletons: Optional[int],
    lock: Optional[Any],
) -> Any:
    """Return or create singleton (None is a valid cached value)."""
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
    create_instance,
    getter,
    setter,
    current_var: contextvars.ContextVar,
    error_message: str,
    lock: Optional[Any],
) -> Any:
    """Return or create scoped (None is a valid cached value)."""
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

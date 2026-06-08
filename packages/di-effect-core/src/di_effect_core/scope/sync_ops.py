"""Sync scope cache helpers.

Responsibility: Provide sync cache operations so scope management stays focused.
Usage: Internal helpers used by ScopeManager for scoped resolution.
Boundary: No injector resolution or registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import TYPE_CHECKING

from di_effect_core.keys.core import DepKey
from di_effect_core.scope.context import _SCOPE_MISSING
from di_effect_core.scope.runtime.instances import require_active_scope

if TYPE_CHECKING:
    from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Public API
# ============================================================================


def get_or_create_singleton(
    *,
    key: DepKey,
    create_instance: Callable[[], object],
    get_singletons: Callable[[], 'MapBackend'],
    set_singletons: Callable[['MapBackend'], None],
    max_singletons: int | None,
    lock: AbstractContextManager[object] | None,
) -> object:
    """Return or create singleton (None is a valid cached value)."""
    singletons = get_singletons()
    cached = singletons.get(key, _SCOPE_MISSING)
    if cached is not _SCOPE_MISSING:
        return cached

    if lock is not None:
        with lock:
            singletons = get_singletons()
            cached = singletons.get(key, _SCOPE_MISSING)
            if cached is not _SCOPE_MISSING:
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


def get_or_create_scoped(
    *,
    key: DepKey,
    create_instance: Callable[[], object],
    getter: Callable[[DepKey], object],
    setter: Callable[[DepKey, object], None],
    current_var: contextvars.ContextVar,
    error_message: str,
    lock: AbstractContextManager[object] | None,
) -> object:
    """Return or create scoped (None is a valid cached value)."""
    instance = getter(key)
    if instance is not _SCOPE_MISSING:
        return instance
    require_active_scope(current_var, error_message)
    if lock is not None:
        with lock:
            instance = getter(key)
            if instance is not _SCOPE_MISSING:
                return instance
            require_active_scope(current_var, error_message)
            created = create_instance()
            setter(key, created)
            return created
    created = create_instance()
    setter(key, created)
    return created


# ============================================================================
# Private Helpers
# ============================================================================


def _check_singleton_limit(singletons: 'MapBackend', max_singletons: int | None) -> None:
    if max_singletons is None:
        return
    if len(singletons) >= max_singletons:
        from di_effect_core.exceptions.runtime.capacity import CacheSizeExceededError

        raise CacheSizeExceededError(cache_size=len(singletons) + 1, limit=max_singletons)

"""Scoped instance access helpers.

Responsibility: read, write, and validate request/session scoped instances.
Usage: import when scope caches need consistent request/session access semantics.
Boundary: scoped instance access only; no context activation, cleanup, or waiter lifecycle.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars

from di_effect_core.exceptions.resolution.scope import InvalidScopeError
from di_effect_core.keys.core import DepKey
from di_effect_core.scope.context import _SCOPE_MISSING
from di_effect_core.scope.runtime.active import REQUEST_SCOPE_CONTEXT_VAR
from di_effect_core.scope.runtime.active import SESSION_SCOPE_BINDING_VAR

# ============================================================================
# Public API
# ============================================================================


def get_scoped_instance(current_var: contextvars.ContextVar, dep_key: DepKey) -> object:
    """Return scoped instance or SCOPE_MISSING when not found."""
    current_scope = current_var.get()
    if current_scope is None:
        return _SCOPE_MISSING
    if current_var is SESSION_SCOPE_BINDING_VAR:
        return current_scope.scope._get_raw(dep_key)  # pylint: disable=protected-access
    return current_scope._get_raw(dep_key)  # pylint: disable=protected-access


def get_raw_request_instance(dep_key: DepKey) -> object:
    """Return raw request-scoped instance or SCOPE_MISSING for cache checks."""
    return get_scoped_instance(REQUEST_SCOPE_CONTEXT_VAR, dep_key)


def get_raw_session_instance(dep_key: DepKey) -> object:
    """Return raw session-scoped instance or SCOPE_MISSING for cache checks."""
    return get_scoped_instance(SESSION_SCOPE_BINDING_VAR, dep_key)


def set_scoped_instance(
    current_var: contextvars.ContextVar,
    dep_key: DepKey,
    instance: object,
    error_message: str,
) -> None:
    """Set one scoped instance into the active request or session scope."""
    current_scope = current_var.get()
    if current_scope is None:
        raise InvalidScopeError(error_message)
    if current_var is SESSION_SCOPE_BINDING_VAR:
        current_scope.scope = current_scope.scope.set(dep_key, instance, version_owned=True)
        return
    current_var.set(current_scope.set(dep_key, instance, version_owned=True))


def require_active_scope(current_var: contextvars.ContextVar, error_message: str) -> None:
    """Require an active scope before creating scoped instances."""
    if current_var.get() is None:
        raise InvalidScopeError(error_message)

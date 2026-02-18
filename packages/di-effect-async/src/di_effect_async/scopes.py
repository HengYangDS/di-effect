"""Async scope context helpers.

Responsibility: Expose async context managers for request and session scopes.
Usage: Use to bind scope lifetimes in async flows.
Boundary: Does not create scope policies or DI bindings.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_compat.contextlib import asynccontextmanager
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'request_scope',
    'session_scope',
    'tenant_scope',
]

# ============================================================================
# Public API
# ============================================================================


@asynccontextmanager
async def request_scope(**bindings):
    """Async request scope wrapper around ScopeManager.enter_scope."""
    with ScopeManager.enter_scope(**bindings) as scope_context:
        yield scope_context


@asynccontextmanager
async def session_scope(**bindings):
    """Async session scope wrapper around ScopeManager.enter_session."""
    with ScopeManager.enter_session(**bindings) as scope_context:
        yield scope_context


@asynccontextmanager
async def tenant_scope(**bindings):
    """Alias for session scope."""
    async with session_scope(**bindings) as scope_context:
        yield scope_context

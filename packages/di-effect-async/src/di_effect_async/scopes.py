"""Async scope helpers."""

from di_effect_compat.contextlib import asynccontextmanager
from di_effect_core.scope import ScopeManager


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


__all__ = [
    'request_scope',
    'session_scope',
    'tenant_scope',
]

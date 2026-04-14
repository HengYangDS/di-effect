"""Async scope context helpers.

Responsibility: Expose async context managers for request and session scopes.
Usage: Use to bind scope lifetimes in async flows.
Boundary: Does not create scope policies or DI bindings.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import AsyncIterator

from di_effect_compat.contextlib import asynccontextmanager
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'request_scope',
    'session_scope',
]

# ============================================================================
# Public API
# ============================================================================


@asynccontextmanager
async def request_scope(**bindings: Any) -> AsyncIterator[ScopeContext]:
    """Enter a request scope through the async wrapper.

    Args:
        **bindings (Any): Dependency bindings to seed the request scope.

    Yields:
        ScopeContext: Active request scope context.
    """
    with ScopeManager.enter_scope(**bindings) as scope_context:
        yield scope_context


@asynccontextmanager
async def session_scope(**bindings: Any) -> AsyncIterator[ScopeContext]:
    """Enter a session scope through the async wrapper.

    Args:
        **bindings (Any): Dependency bindings to seed the session scope.

    Yields:
        ScopeContext: Active session scope context.
    """
    with ScopeManager.enter_session(**bindings) as scope_context:
        yield scope_context

"""Async scope context helpers.

Responsibility: Expose async wrappers around request and session scope entrypoints.
Usage: Use when async flows need direct scope lifetimes without injector wrappers.
Boundary: No registry mutation or hook emission.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Public API
# ============================================================================


@asynccontextmanager
async def request_scope(**bindings: object) -> AsyncGenerator[ScopeContext, None]:
    """Enter a request scope through an async wrapper."""
    with ScopeManager.enter_scope(**bindings) as scope_context:
        yield scope_context


@asynccontextmanager
async def session_scope(**bindings: object) -> AsyncGenerator[ScopeContext, None]:
    """Enter a session scope through an async wrapper."""
    with ScopeManager.enter_session(**bindings) as scope_context:
        yield scope_context

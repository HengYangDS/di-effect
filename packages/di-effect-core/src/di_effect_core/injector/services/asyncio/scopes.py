"""Async scope helpers for injector composition.

Responsibility: Adapt the shared scope lifecycle to asynchronous context entry.
Usage: Used by AsyncInjector to keep scope handling isolated.
Boundary: No registry mutation or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from attrs import frozen

from di_effect_core.injector.protocols import AsyncInjectorContext
from di_effect_core.injector.services.sync.scopes import Scopes

# ============================================================================
# Public API
# ============================================================================


@frozen
class AsyncScopes:
    """Async scope helpers bound to an injector context."""

    _ctx: AsyncInjectorContext

    @asynccontextmanager
    async def scope(self, **bindings: object) -> AsyncGenerator[AsyncInjectorContext]:
        """Enter a request scope asynchronously."""
        with Scopes(self._ctx).scope(**bindings):
            yield self._ctx

    @asynccontextmanager
    async def session_scope(self, **bindings: object) -> AsyncGenerator[AsyncInjectorContext]:
        """Enter a session scope asynchronously."""
        with Scopes(self._ctx).session_scope(**bindings):
            yield self._ctx

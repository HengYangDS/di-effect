"""Async scope helpers for injector composition.

Responsibility: Provide async scope context helpers with hook emission.
Usage: Used by AsyncInjector to keep scope handling isolated.
Boundary: No registry mutation or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from collections.abc import AsyncIterator
from collections.abc import Callable
from collections.abc import Mapping
from contextlib import AbstractContextManager

from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.payloads import scope_event
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.protocols import AsyncInjectorContext
from di_effect_core.injector.scopes import build_scope_stats
from di_effect_core.scope.manager import ScopeManager
from di_effect_foundation.runtime.attrs import frozen
from di_effect_foundation.stdlib.contextlib import asynccontextmanager

# ============================================================================
# Public API
# ============================================================================


@frozen
class AsyncScopes:
    """Async scope helpers bound to an injector context."""

    _ctx: AsyncInjectorContext

    @asynccontextmanager
    async def scope(self, **bindings: object) -> AsyncIterator[AsyncInjectorContext]:
        """Enter a request scope asynchronously."""
        async with _scope_context_async(
            self._ctx,
            scope_name='request',
            enter_scope=ScopeManager.enter_scope,
            bindings=bindings,
        ) as injector:
            yield injector

    @asynccontextmanager
    async def session_scope(self, **bindings: object) -> AsyncIterator[AsyncInjectorContext]:
        """Enter a session scope asynchronously."""
        async with _scope_context_async(
            self._ctx,
            scope_name='session',
            enter_scope=ScopeManager.enter_session,
            bindings=bindings,
        ) as injector:
            yield injector


# ============================================================================
# Private Helpers
# ============================================================================


@asynccontextmanager
async def _scope_context_async(
    injector: AsyncInjectorContext,
    *,
    scope_name: str,
    enter_scope: Callable[..., AbstractContextManager[object]],
    bindings: Mapping[str, object],
) -> AsyncIterator[AsyncInjectorContext]:
    """Return scope context async."""
    scope_id = new_scope_id()
    with event_context(scope_id=scope_id):
        context = build_hook_context(
            injector._version,
            injector._graph_version,
            [],
            scope_name,
            backend_info=injector._map_backend_info,
        )
        injector._hooks.emit_event(
            scope_event(
                'di.scope.enter',
                scope_name,
                context,
                bindings=bindings,
            )
        )
        start = time.perf_counter()
        with enter_scope(**bindings) as scope_context:
            try:
                yield injector
            finally:
                stats = build_scope_stats(scope_context, start_time=start, bindings=bindings)
                injector._hooks.emit_event(
                    scope_event(
                        'di.scope.exit',
                        scope_name,
                        context,
                        stats=stats,
                    )
                )

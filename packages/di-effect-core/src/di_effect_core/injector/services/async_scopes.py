"""Async scope helpers for injector composition.

Responsibility: Provide async scope context helpers with hook emission.
Usage: Used by AsyncInjector to keep scope handling isolated.
Boundary: No registry mutation or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Any
from typing import AsyncIterator
from typing import Mapping

from di_effect_compat.contextlib import asynccontextmanager
from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.payloads import scope_event
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.protocols import AsyncInjectorContext
from di_effect_core.scope._shared import _build_scope_stats
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncScopes',
]

# ============================================================================
# Public API
# ============================================================================


class AsyncScopes:
    """Async scope helpers bound to an injector context."""

    def __init__(self, ctx: AsyncInjectorContext) -> None:
        """Initialize async scope helpers.

        Args:
            ctx (AsyncInjectorContext): Async injector context.
        """
        self._ctx = ctx

    @asynccontextmanager
    async def scope(self, **bindings: Any) -> AsyncIterator[AsyncInjectorContext]:
        """Enter a request scope asynchronously.

        Args:
            **bindings (Any): Dependency bindings used to seed the request scope.

        Yields:
            AsyncInjectorContext: Injector context bound to the active request scope.
        """
        async with _scope_context_async(
            self._ctx,
            scope_name='request',
            enter_scope=ScopeManager.enter_scope,
            bindings=bindings,
        ) as injector:
            yield injector

    @asynccontextmanager
    async def session_scope(self, **bindings: Any) -> AsyncIterator[AsyncInjectorContext]:
        """Enter a session scope asynchronously.

        Args:
            **bindings (Any): Dependency bindings used to seed the session scope.

        Yields:
            AsyncInjectorContext: Injector context bound to the active session scope.
        """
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
    enter_scope: Any,
    bindings: Mapping[str, Any],
) -> AsyncIterator[AsyncInjectorContext]:
    """Return scope context async.

    Args:
        injector (AsyncInjectorContext): Injector context associated with the scope.
        scope_name (str): Scope name emitted in hook events.
        enter_scope (Any): Scope entry callable used to bind the scope.
        bindings (Mapping[str, Any]): Dependency bindings used to seed the scope.

    Yields:
        AsyncInjectorContext: Injector context bound to the active scope.
    """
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
                stats = _build_scope_stats(scope_context, start_time=start, bindings=bindings)
                injector._hooks.emit_event(
                    scope_event(
                        'di.scope.exit',
                        scope_name,
                        context,
                        stats=stats,
                    )
                )

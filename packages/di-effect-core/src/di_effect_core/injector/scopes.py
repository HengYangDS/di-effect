"""Scope context helpers for Injector."""

# ============================================================================
# Imports
# ============================================================================

import time
from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_core.events import event_context
from di_effect_core.events import new_scope_id
from di_effect_core.events import scope_event
from di_effect_core.hooks import HookManager
from di_effect_core.hooks import build_hook_context
from di_effect_core.keys import DepKey
from di_effect_core.registry import Registration
from di_effect_core.registry import Scope
from di_effect_core.scope import ScopeManager
from di_effect_core.scope import _build_scope_stats

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_is_cached',
    '_scope_context',
    '_session_context',
]

# ============================================================================
# Private Helpers
# ============================================================================


@contextmanager
def _scope_context(hooks: HookManager, registry_version: int, graph_version: int, **bindings: Any):
    with _scope_context_base(
        hooks,
        registry_version,
        graph_version,
        scope_name='request',
        enter_scope=ScopeManager.enter_scope,
        bindings=bindings,
    ) as scope_context:
        yield scope_context


@contextmanager
def _session_context(
    hooks: HookManager, registry_version: int, graph_version: int, **bindings: Any
):
    with _scope_context_base(
        hooks,
        registry_version,
        graph_version,
        scope_name='session',
        enter_scope=ScopeManager.enter_session,
        bindings=bindings,
    ) as scope_context:
        yield scope_context


@contextmanager
def _scope_context_base(
    hooks: HookManager,
    registry_version: int,
    graph_version: int,
    *,
    scope_name: str,
    enter_scope: Callable[..., Any],
    bindings: Mapping[str, Any],
):
    scope_id = new_scope_id()
    with event_context(scope_id=scope_id):
        context = build_hook_context(
            registry_version,
            graph_version,
            [],
            scope_name,
        )
        hooks.emit_event(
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
                yield scope_context
            finally:
                stats = _build_scope_stats(scope_context, start_time=start, bindings=bindings)
                hooks.emit_event(
                    scope_event(
                        'di.scope.exit',
                        scope_name,
                        context,
                        stats=stats,
                    )
                )


def _is_cached(scope: ScopeManager, key: DepKey, reg: Optional[Registration]) -> bool:
    if reg is None:
        return False
    if reg.scope == Scope.SINGLETON:
        return key in scope._singletons  # pylint: disable=protected-access
    if reg.scope == Scope.REQUEST:
        return scope.get_request_instance(key) is not None
    if reg.scope == Scope.SESSION:
        return scope.get_session_instance(key) is not None
    return False

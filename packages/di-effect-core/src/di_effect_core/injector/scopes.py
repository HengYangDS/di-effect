"""Scope helpers for injector context.

Responsibility: Provide scope context utilities for injector so call sites stay consistent.
Usage: Use when managing scope lifetimes in injector.
Boundary: No scope definitions; see core scope module.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Mapping
from contextlib import AbstractContextManager
from contextlib import contextmanager
from typing import TypeVar
from typing import cast

from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.payloads import scope_event
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.context import _SCOPE_MISSING
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Definition Bindings
# ============================================================================

_ScopeT = TypeVar("_ScopeT")

# ============================================================================
# Public API
# ============================================================================


def build_scope_stats(
    scope_context: object,
    *,
    start_time: float,
    bindings: Mapping[str, object],
) -> dict:
    """Build scope statistics for a completed scope operation."""
    context = _scope_context_for_stats(scope_context)
    return {
        "duration_ms": (time.perf_counter() - start_time) * 1000,
        "bindings_count": len(bindings),
        "instances_created": len(context._instances),  # pylint: disable=protected-access
    }


@contextmanager
def request_scope_context(
    hooks: HookManager,
    registry_version: int,
    graph_version: int,
    *,
    backend_info: dict | None = None,
    **bindings: object,
) -> Generator[object, None, None]:
    """Return scope context."""
    with scope_context_base(
        hooks,
        registry_version,
        graph_version,
        scope_name="request",
        enter_scope=ScopeManager.enter_scope,
        backend_info=backend_info,
        bindings=bindings,
    ) as scope_context:
        yield scope_context


@contextmanager
def session_context(
    hooks: HookManager,
    registry_version: int,
    graph_version: int,
    *,
    backend_info: dict | None = None,
    **bindings: object,
) -> Generator[object, None, None]:
    """Return session context."""
    with scope_context_base(
        hooks,
        registry_version,
        graph_version,
        scope_name="session",
        enter_scope=ScopeManager.enter_session,
        backend_info=backend_info,
        bindings=bindings,
    ) as scope_context:
        yield scope_context


@contextmanager
def scope_context_base(
    hooks: HookManager,
    registry_version: int,
    graph_version: int,
    *,
    scope_name: str,
    enter_scope: Callable[..., object],
    backend_info: dict | None,
    bindings: Mapping[str, object],
) -> Generator[_ScopeT, None, None]:
    """Return scope context base."""
    scope_id = new_scope_id()

    def hook_context() -> dict[str, object]:
        return build_hook_context(
            registry_version,
            graph_version,
            [],
            scope_name,
            backend_info=backend_info,
        )

    with event_context(scope_id=scope_id):
        if hooks.has_listeners():
            hooks.emit_event(
                scope_event(
                    "di.scope.enter",
                    scope_name,
                    hook_context(),
                    bindings=bindings,
                )
            )
        start = time.perf_counter()
        scope_factory = cast("Callable[..., AbstractContextManager[_ScopeT]]", enter_scope)
        with scope_factory(**bindings) as scope_context:
            try:
                yield scope_context
            finally:
                if hooks.has_listeners():
                    stats = build_scope_stats(scope_context, start_time=start, bindings=bindings)
                    hooks.emit_event(
                        scope_event(
                            "di.scope.exit",
                            scope_name,
                            hook_context(),
                            stats=stats,
                        )
                    )


def is_cached(scope: ScopeManager, key: DepKey, reg: Registration | None) -> bool:
    """Return whether the dependency is cached in the scope."""
    if reg is None:
        return False
    if reg.scope == Scope.SINGLETON:
        return key in scope._singletons  # pylint: disable=protected-access
    if reg.scope == Scope.REQUEST:
        current = ScopeManager.current()
        if current is None:
            return False
        return current._get_raw(key) is not _SCOPE_MISSING  # pylint: disable=protected-access
    if reg.scope == Scope.SESSION:
        current = ScopeManager.current_session()
        if current is None:
            return False
        return current._get_raw(key) is not _SCOPE_MISSING  # pylint: disable=protected-access
    return False


# ============================================================================
# Private Helpers
# ============================================================================


def _scope_context_for_stats(scope_context: object) -> ScopeContext:
    """Return a ScopeContext for stats extraction."""
    context = getattr(scope_context, "scope", None)
    if isinstance(context, ScopeContext):
        return context
    return cast("ScopeContext", scope_context)
